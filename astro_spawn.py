# -*- coding: utf-8 -*-
"""
Astroneer 刷物品模块（UE4 UFunction 调用，v0.1）
=================================================
思路来自开源项目 TheDarkGuardian/Astroneer-Trainer 的 GameThreadInvoker.cs：

  在游戏进程里申请一页可执行内存，复制一份 PlayerController 的虚表（shadow vtable），
  只把其中的 PlayController::Tick 槽位（vtbl+0x468）换成我们的“调度桩”：
  每当游戏线程跑 Tick 时，如果信箱里有待办（State==1），就调用
  UObject::ProcessEvent(PlayerController, SpawnActorAndAttemptPackage, 参数)，
  让游戏自己在“玩家面前”生成指定物品。
  调用完成后把虚表指针还原并释放内存（非破坏性，不写游戏代码段）。

用法：
    import astro_cheats as ac, astro_spawn as sp
    ue = ac.connect(); g = ac.Game(ue); g.refresh()
    s = sp.Spawner(ue)
    print(sp.spawn_by_classname(s, ue, g.pc, g.pawn, 'Oxygenator_T1_C', count=1))
    s.unhook()

仅单人 / 自己是房主时有效。
"""

import ctypes
import struct
import time
from ctypes import wintypes as w

import astro_mem_tool as am
from astro_i18n import t

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_size_t, w.DWORD, w.DWORD]
k32.VirtualFreeEx.restype = w.BOOL
k32.VirtualFreeEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_size_t, w.DWORD]

# ---- UE4 结构体偏移（与 astro_reflect / 参考项目一致） ----
OFF_CLASS = 0x10
OFF_NAME = 0x18
OFF_SUPER = 0x40
OFF_CHILDREN = 0x48
OFF_CDO = 0x118
OFF_NEXT = 0x28
ITEM_SIZE = 24
ELEMENTS_PER_CHUNK = 65536

# ---- 已校验（Astroneer 1.47.12.0 Steam）的虚表偏移 ----
VTBL_PROCESS_EVENT = 0x220      # UObject::ProcessEvent
VTBL_PLAYCONTROLLER_TICK = 0x468  # APlayController::Tick(float)
COMPONENT_TO_WORLD = 0x1D0      # RootComponent 里的 FTransform

PAGE_SIZE = 0x4000
SHADOW_VTBL_SIZE = 0x2000
STUB_OFF = 0x2800
MAILBOX_OFF = 0x2900
PARAMS_OFF = 0x2A00


# ---------------------------------------------------------------- 反射辅助
def scan_classes(ue, wanted):
    """一次性扫 GObjects，把所有名字在 wanted 里的 UClass 指针找出来（结果缓存在 ue 上）。"""
    cache = getattr(ue, '_class_cache', None)
    if cache is None:
        cache = {}
        ue._class_cache = cache
    need = set(wanted) - set(cache)
    if not need:
        return cache
    tr = ue.t
    chunks_ptr = ue.u64(ue.GObjects)
    num = ue.i32(ue.GObjects + 0x14)
    if not chunks_ptr or num <= 0 or num > 3_000_000:
        return cache
    nchunks = (num + ELEMENTS_PER_CHUNK - 1) // ELEMENTS_PER_CHUNK
    raw = tr.read(chunks_ptr, nchunks * 8)
    if not raw:
        return cache
    ptrs = struct.unpack('<%dQ' % nchunks, raw)

    h = tr.h
    u32buf = ctypes.c_uint32()
    got = ctypes.c_size_t()

    def rd_u32(a):
        if not k32.ReadProcessMemory(h, ctypes.c_void_p(a), ctypes.byref(u32buf), 4, ctypes.byref(got)):
            return 0
        return u32buf.value

    for c in range(nchunks):
        chunk = ptrs[c]
        if not chunk:
            continue
        cnt = min(ELEMENTS_PER_CHUNK, num - c * ELEMENTS_PER_CHUNK)
        buf = tr.read(chunk, cnt * ITEM_SIZE)
        if not buf:
            continue
        for i in range(cnt):
            off = i * ITEM_SIZE
            obj = struct.unpack_from('<Q', buf, off)[0]
            if not obj:
                continue
            flags = struct.unpack_from('<I', buf, off + 8)[0]
            if flags & 0x20000000:          # PendingKill / Unreachable
                continue
            idx = rd_u32(obj + OFF_NAME)     # FName 索引在对象自身内存里
            if not idx:
                continue
            nm = ue.fname(idx)
            if nm in need:
                cls = ue.u64(obj + OFF_CLASS)
                cn = ue.fname(rd_u32(cls + OFF_NAME)) if cls else ''
                if cn in ('Class', 'BlueprintGeneratedClass'):
                    cache[nm] = obj
                    need.discard(nm)
                    if not need:
                        return cache
    return cache


def scan_instances(ue, class_names):
    """扫一遍 GObjects，返回 {类名: [该类的实例对象指针...]}（跳过 CDO / Default__ 模板）。
    用于找 PrinterComponent、FuelConsumerComponent、ItemComponent 等组件的实例。"""
    cache = scan_classes(ue, list(class_names))
    clsmap = {cache[n]: n for n in class_names if cache.get(n)}
    out = {n: [] for n in class_names}
    if not clsmap:
        return out
    tr = ue.t
    h = tr.h
    chunks_ptr = ue.u64(ue.GObjects)
    num = ue.i32(ue.GObjects + 0x14)
    if not chunks_ptr or num <= 0 or num > 3_000_000:
        return out
    nchunks = (num + ELEMENTS_PER_CHUNK - 1) // ELEMENTS_PER_CHUNK
    raw = tr.read(chunks_ptr, nchunks * 8)
    if not raw:
        return out
    ptrs = struct.unpack('<%dQ' % nchunks, raw)
    buf_obj = ctypes.create_string_buffer(0x20)
    got = ctypes.c_size_t()
    RPM = k32.ReadProcessMemory
    for c in range(nchunks):
        chunk = ptrs[c]
        if not chunk:
            continue
        cnt = min(ELEMENTS_PER_CHUNK, num - c * ELEMENTS_PER_CHUNK)
        buf = tr.read(chunk, cnt * ITEM_SIZE)
        if not buf:
            continue
        for i in range(cnt):
            off = i * ITEM_SIZE
            obj = struct.unpack_from('<Q', buf, off)[0]
            if not obj:
                continue
            flags = struct.unpack_from('<I', buf, off + 8)[0]
            if flags & 0x20000000:
                continue
            if not RPM(h, ctypes.c_void_p(obj + OFF_CLASS), buf_obj, 8, ctypes.byref(got)):
                continue
            cls = struct.unpack_from('<Q', buf_obj.raw, 0)[0]
            nm = clsmap.get(cls)
            if nm:
                out[nm].append(obj)
    # 过滤掉 CDO（对象名带 Default__，或 Outer 是 Default__xxx 模板组件）以及 _GEN_VARIABLE
    for nm in out:
        if not out[nm]:
            continue
        clean = []
        for o in out[nm]:
            on = ue.obj_name(o)
            if on.startswith('Default__') or on.endswith('_GEN_VARIABLE'):
                continue
            outer = ue.u64(o + 0x20)
            if outer and ue.obj_name(outer).startswith('Default__'):
                continue
            clean.append(o)
        out[nm] = clean
    return out


def scan_instances_by_name(ue, class_names):
    """按“类名”匹配实例（v2.3）。有些蓝图类（如 AtmosphericCondenser_C / MineralExtractor_C）在内存里
    存在多个同名的 UClass 对象，scan_instances 按类指针精确匹配会漏掉；这里改成逐对象读类名再比较。"""
    want = set(class_names)
    out = {n: [] for n in class_names}
    tr = ue.t
    h = tr.h
    chunks_ptr = ue.u64(ue.GObjects)
    num = ue.i32(ue.GObjects + 0x14)
    if not chunks_ptr or num <= 0 or num > 3_000_000:
        return out
    nchunks = (num + ELEMENTS_PER_CHUNK - 1) // ELEMENTS_PER_CHUNK
    raw = tr.read(chunks_ptr, nchunks * 8)
    if not raw:
        return out
    ptrs = struct.unpack('<%dQ' % nchunks, raw)
    name_cache = {}
    buf_obj = ctypes.create_string_buffer(0x20)
    got = ctypes.c_size_t()
    RPM = k32.ReadProcessMemory
    for c in range(nchunks):
        chunk = ptrs[c]
        if not chunk:
            continue
        cnt = min(ELEMENTS_PER_CHUNK, num - c * ELEMENTS_PER_CHUNK)
        buf = tr.read(chunk, cnt * ITEM_SIZE)
        if not buf:
            continue
        for i in range(cnt):
            off = i * ITEM_SIZE
            obj = struct.unpack_from('<Q', buf, off)[0]
            if not obj:
                continue
            flags = struct.unpack_from('<I', buf, off + 8)[0]
            if flags & 0x20000000:
                continue
            if not RPM(h, ctypes.c_void_p(obj + OFF_CLASS), buf_obj, 8, ctypes.byref(got)):
                continue
            cls = struct.unpack_from('<Q', buf_obj.raw, 0)[0]
            nm = name_cache.get(cls)
            if nm is None:
                try:
                    nm = ue.obj_name(cls) or ''
                except Exception:
                    nm = ''
                name_cache[cls] = nm
            if nm in want:
                out[nm].append(obj)
    for nm in out:
        if not out[nm]:
            continue
        clean = []
        for o in out[nm]:
            on = ue.obj_name(o)
            if on.startswith('Default__') or on.endswith('_GEN_VARIABLE'):
                continue
            outer = ue.u64(o + 0x20)
            if outer and ue.obj_name(outer).startswith('Default__'):
                continue
            clean.append(o)
        out[nm] = clean
    return out


def find_u_function(ue, obj, fn_name):
    """在对象所属类（含父类）的 Children 里找名为 fn_name 的 UFunction。"""
    cls = ue.u64(obj + OFF_CLASS)
    guard = 0
    while cls and guard < 32:
        guard += 1
        child = ue.u64(cls + OFF_CHILDREN)
        g = 0
        while child and g < 2048:
            g += 1
            if ue.obj_name(child) == fn_name:
                c2 = ue.u64(child + OFF_CLASS)
                if c2 and ue.fname(ue.u32(c2 + OFF_NAME)) == 'Function':
                    return child
            child = ue.u64(child + OFF_NEXT)
        cls = ue.u64(cls + OFF_SUPER)
    return 0


def module_size(pid, exe_name='Astro-Win64-Shipping.exe'):
    """返回 (base, size)。用于校验函数地址是否落在游戏模块内。"""
    import astro_reflect as ar
    h = k32.OpenProcess(0x0410, False, pid)
    if not h:
        return 0, 0
    try:
        arr = (w.HMODULE * 1024)()
        need = w.DWORD()
        if not ar.psapi.EnumProcessModulesEx(h, arr, ctypes.sizeof(arr), ctypes.byref(need), 0x03):
            return 0, 0
        n = need.value // ctypes.sizeof(w.HMODULE)
        for i in range(n):
            buf = ctypes.create_unicode_buffer(520)
            ar.psapi.GetModuleFileNameExW(h, arr[i], buf, 520)
            if buf.value.lower().endswith(exe_name.lower()):
                mi = ar.MODULEINFO()
                ar.psapi.GetModuleInformation(h, arr[i], ctypes.byref(mi), ctypes.sizeof(mi))
                return (mi.lpBaseOfDll or 0), mi.SizeOfImage
        return 0, 0
    finally:
        k32.CloseHandle(h)


def build_stub(mailbox_addr):
    """75 字节 x64 调度桩（与参考项目 GameThreadInvoker.BuildGameThreadDispatcherStub 一致）。"""
    s = bytearray()
    a = lambda *bs: s.extend(bs)
    a(0x48, 0xB8); s.extend(struct.pack('<Q', mailbox_addr))       # mov rax, mailbox
    a(0x83, 0x38, 0x01)                                            # cmp dword [rax], 1
    a(0x75, 0x39)                                                  # jne +0x39 -> 0x48
    a(0x51)                                                        # push rcx
    a(0x53)                                                        # push rbx
    a(0x48, 0x83, 0xEC, 0x38)                                      # sub rsp, 0x38
    a(0x48, 0x89, 0xC3)                                            # mov rbx, rax
    a(0xF3, 0x0F, 0x11, 0x4C, 0x24, 0x20)                          # movss [rsp+20], xmm1
    a(0xC7, 0x03, 0x02, 0x00, 0x00, 0x00)                          # mov dword [rbx], 2 (执行中)
    a(0x48, 0x8B, 0x4B, 0x08)                                      # mov rcx, [rbx+8]
    a(0x48, 0x8B, 0x53, 0x10)                                      # mov rdx, [rbx+0x10]
    a(0x4C, 0x8B, 0x43, 0x18)                                      # mov r8,  [rbx+0x18]
    a(0xFF, 0x53, 0x20)                                            # call qword [rbx+0x20] (ProcessEvent)
    a(0xC7, 0x03, 0x03, 0x00, 0x00, 0x00)                          # mov dword [rbx], 3 (完成)
    a(0xF3, 0x0F, 0x10, 0x4C, 0x24, 0x20)                          # movss xmm1, [rsp+20]
    a(0x48, 0x89, 0xD8)                                            # mov rax, rbx
    a(0x48, 0x83, 0xC4, 0x38)                                      # add rsp, 0x38
    a(0x5B)                                                        # pop rbx
    a(0x59)                                                        # pop rcx
    a(0xFF, 0x60, 0x28)                                            # jmp qword [rax+0x28] (OrigTick)
    return bytes(s)


# ---------------------------------------------------------------- 调度器
class Spawner:
    def __init__(self, ue, pid=None):
        self.ue = ue
        self.tr = ue.t
        self.pid = pid or getattr(self.tr, 'pid', 0)
        self.page = 0
        self.hooked_pc = 0
        self.orig_vtbl = 0
        self.pe_addr = 0
        self.orig_tick = 0
        self.spawn_ufunc = 0

    # -------- hook --------
    def ensure_hooked(self, pc):
        """返回 (ok, err)。"""
        if not pc:
            return False, t('找不到 PlayerController')
        if self.page and self.hooked_pc == pc and self.ue.u64(pc) == self.page:
            # 更新一下目标对象/UFunction（游戏可能重建了对象）
            mb = self.page + MAILBOX_OFF
            self.tr.write(mb + 0x08, struct.pack('<Q', pc))
            self.tr.write(mb + 0x10, struct.pack('<Q', self.spawn_ufunc))
            return True, ''
        if self.page:
            self.unhook(write_back=True)

        ue = self.ue
        ufunc = find_u_function(ue, pc, 'SpawnActorAndAttemptPackage')
        if not ufunc:
            return False, t('找不到 SpawnActorAndAttemptPackage 函数')
        orig = ue.u64(pc)
        if not orig or orig < 0x10000:
            return False, t('PlayerController 虚表读取失败')
        pe = ue.u64(orig + VTBL_PROCESS_EVENT)
        tick = ue.u64(orig + VTBL_PLAYCONTROLLER_TICK)
        base, size = module_size(self.pid) if self.pid else (0, 0)
        if base and size:
            if not (base <= pe < base + size) or not (base <= tick < base + size):
                # v2.6：上次若被强杀/异常退出，虚表可能还指着残留的跳板页（Tick 是堆地址）。
                # 这时用类默认对象（CDO）上的原版虚表来恢复。
                rec = self._recover_vtbl(pc)
                if rec:
                    orig = rec
                    pe = ue.u64(orig + VTBL_PROCESS_EVENT)
                    tick = ue.u64(orig + VTBL_PLAYCONTROLLER_TICK)
                if not (base <= pe < base + size) or not (base <= tick < base + size):
                    return False, t('ProcessEvent / Tick 地址校验失败（游戏版本可能变了）')
        else:
            if pe < 0x10000 or tick < 0x10000:
                return False, t('ProcessEvent / Tick 地址无效')

        # 分块拷贝原虚表
        vt = bytearray()
        for off in range(0, SHADOW_VTBL_SIZE, 0x100):
            chunk = self.tr.read(orig + off, 0x100)
            if not chunk:
                break
            vt.extend(chunk)
        if len(vt) < VTBL_PLAYCONTROLLER_TICK + 8:
            return False, t('虚表拷贝不完整')

        page = k32.VirtualAllocEx(self.tr.h, None, PAGE_SIZE, 0x3000, 0x40)  # COMMIT|RESERVE, RWX
        if not page:
            return False, t('游戏进程内申请内存失败 (%d)') % ctypes.get_last_error()

        stub_addr = page + STUB_OFF
        mailbox_addr = page + MAILBOX_OFF
        params_addr = page + PARAMS_OFF

        struct.pack_into('<Q', vt, VTBL_PLAYCONTROLLER_TICK, stub_addr)

        mailbox = bytearray(0x30)
        struct.pack_into('<i', mailbox, 0x00, 0)
        struct.pack_into('<Q', mailbox, 0x08, pc)
        struct.pack_into('<Q', mailbox, 0x10, ufunc)
        struct.pack_into('<Q', mailbox, 0x18, params_addr)
        struct.pack_into('<Q', mailbox, 0x20, pe)
        struct.pack_into('<Q', mailbox, 0x28, tick)

        stub = build_stub(mailbox_addr)

        ok = (self.tr.write(page, bytes(vt)) and
              self.tr.write(stub_addr, stub) and
              self.tr.write(mailbox_addr, bytes(mailbox)))
        if not ok:
            k32.VirtualFreeEx(self.tr.h, page, 0, 0x8000)
            return False, t('调度代码写入失败')

        # 原子替换实例虚表指针
        if not self.tr.write(pc, struct.pack('<Q', page)):
            k32.VirtualFreeEx(self.tr.h, page, 0, 0x8000)
            return False, t('虚表指针替换失败')

        self.page = page
        self.hooked_pc = pc
        self.orig_vtbl = orig
        self.pe_addr = pe
        self.orig_tick = tick
        self.spawn_ufunc = ufunc
        return True, ''

    def _recover_vtbl(self, pc):
        """从类默认对象（CDO）上取原版虚表指针（上次异常退出留下残留跳板页时用于恢复）"""
        try:
            cls = self.ue.u64(pc + OFF_CLASS)
            cdo = self.ue.u64(cls + OFF_CDO) if cls else 0
            if not cdo:
                return 0
            cand = self.ue.u64(cdo)
            if not cand or cand < 0x10000:
                return 0
            return cand
        except Exception:
            return 0

    def unhook(self, write_back=True):
        if not self.page:
            return
        try:
            if write_back and self.ue.u64(self.hooked_pc) == self.page:
                self.tr.write(self.hooked_pc, struct.pack('<Q', self.orig_vtbl))
                time.sleep(0.06)   # 等在途的一帧 Tick 退出 stub
            k32.VirtualFreeEx(self.tr.h, self.page, 0, 0x8000)
        except Exception:
            pass
        self.page = 0
        self.hooked_pc = 0
        self.orig_vtbl = 0
        self.pe_addr = 0
        self.orig_tick = 0
        self.spawn_ufunc = 0

    # -------- 读取角色位置/朝向 --------
    def _read_basis(self, ue, pawn):
        rot = (0.0, 0.0, 0.0, 1.0)
        pos = (0.0, 0.0, 0.0)
        fwd = (1.0, 0.0, 0.0)
        right = (0.0, 1.0, 0.0)
        up = (0.0, 0.0, 1.0)

        root = 0
        if ue.prop(pawn, 'RootComponent'):
            root = ue.read_obj(pawn, 'RootComponent')
        if root:
            ctw = self.tr.read(root + COMPONENT_TO_WORLD, 48)
            if ctw:
                qx, qy, qz, qw = struct.unpack_from('<4f', ctw, 0x00)
                px, py, pz = struct.unpack_from('<3f', ctw, 0x10)
                sx, sy, sz = struct.unpack_from('<3f', ctw, 0x20)
                qn = qx * qx + qy * qy + qz * qz + qw * qw
                if (abs(sx - 1) < 0.1 and abs(sy - 1) < 0.1 and abs(sz - 1) < 0.1
                        and 0.8 < qn < 1.2):
                    rot = (qx, qy, qz, qw)
                    pos = (px, py, pz)
                    fwd = (1 - 2 * (qy * qy + qz * qz),
                           2 * (qx * qy + qw * qz),
                           2 * (qx * qz - qw * qy))
                    right = (2 * (qx * qy - qw * qz),
                             1 - 2 * (qx * qx + qz * qz),
                             2 * (qy * qz + qw * qx))
                    up = (2 * (qx * qz + qw * qy),
                          2 * (qy * qz - qw * qx),
                          1 - 2 * (qx * qx + qy * qy))
                    return rot, pos, fwd, right, up
            # 兜底：RelativeLocation
            p = ue.prop(root, 'RelativeLocation')
            if p:
                lb = self.tr.read(root + p['offset'], 12)
                if lb:
                    pos = struct.unpack('<3f', lb)
        return rot, pos, fwd, right, up

    # -------- v2.5：通用 UFunction 调用（在游戏线程里执行） --------
    def find_ufunc(self, actor, fn):
        """在 actor 所属类（含父类）里找 UFunction，按 (类指针, 函数名) 缓存"""
        ue = self.ue
        cls = ue.u64(actor + OFF_CLASS)
        cache = getattr(self, '_uf_cache', None)
        if cache is None:
            cache = self._uf_cache = {}
        key = (cls, fn)
        if key in cache:
            return cache[key]
        uf = 0
        c = cls
        while c and not uf:
            ch = ue.u64(c + OFF_CHILDREN)
            k = 0
            while ch and k < 4000:
                k += 1
                if ue.obj_name(ch) == fn:
                    c2 = ue.u64(ch + OFF_CLASS)
                    if c2 and ue.fname(ue.u32(c2 + OFF_NAME)) == 'Function':
                        uf = ch
                        break
                ch = ue.u64(ch + OFF_NEXT)
            c = ue.u64(c + OFF_SUPER)
        cache[key] = uf
        return uf

    def _call(self, obj, ufunc, pbuf):
        """通过已 hook 的 Tick 桩，在游戏线程里调用 ProcessEvent(obj, ufunc, pbuf)"""
        if not self.page:
            return False
        pa = self.page + PARAMS_OFF
        mb = self.page + MAILBOX_OFF
        if not self.tr.write(pa, bytes(pbuf)):
            return False
        self.tr.write(mb + 0x08, struct.pack('<Q', obj))
        self.tr.write(mb + 0x10, struct.pack('<Q', ufunc))
        self.tr.write(mb + 0x18, struct.pack('<Q', pa))
        self.tr.write(mb + 0x20, struct.pack('<Q', self.pe_addr))
        self.tr.write(mb + 0x28, struct.pack('<Q', self.orig_tick))
        self.tr.write(mb, struct.pack('<i', 1))
        done = False
        for _ in range(120):
            time.sleep(0.008)
            st = self.tr.read(mb, 4)
            if st and struct.unpack('<i', st)[0] == 3:
                done = True
                break
        self.tr.write(mb, struct.pack('<i', 0))
        return done

    def move_actor(self, pc, actor, x, y, z):
        """把任意 Actor 传送到世界坐标 (x,y,z)：调用引擎的 Actor.K2_SetActorLocation。
        返回 (ok, err)。直接改组件坐标只动内存不刷新渲染，必须走游戏线程里的引擎函数才会真的动。"""
        ok, err = self.ensure_hooked(pc)
        if not ok:
            return False, err
        uf = self.find_ufunc(actor, 'K2_SetActorLocation')
        if not uf:
            return False, t('找不到 K2_SetActorLocation')
        pb = bytearray(0x110)
        struct.pack_into('<3f', pb, 0, float(x), float(y), float(z))
        pb[12] = 0      # bSweep = false
        pb[152] = 1     # bTeleport = true
        if not self._call(actor, uf, pb):
            return False, t('游戏线程没响应')
        rv = self.tr.read(self.page + PARAMS_OFF + 153, 1)
        if rv and rv[0]:
            return True, ''
        return False, t('引擎返回失败')

    # -------- 生成 --------
    def spawn(self, pc, pawn, pickup_class, item_type_class, packaged=False, count=1, near=False):
        """返回 (ok, msg)。count 1~50。near=True 时生成在脚边（贴近角色，方便按 E 拾取）。"""
        if not pickup_class:
            return False, t('物品类指针为空')
        ok, err = self.ensure_hooked(pc)
        if not ok:
            return False, err

        rot, pos, fwd, right, up = self._read_basis(self.ue, pawn)
        count = max(1, min(int(count), 50))
        params_addr = self.page + PARAMS_OFF
        mailbox_addr = self.page + MAILBOX_OFF
        spawned = 0

        for i in range(count):
            if near:
                cols = 3
                fwd_dist = 55.0 + (i // cols) * 34.0
                side_dist = ((i % cols) - 1.0) * 28.0
                up_dist = 12.0
            else:
                cols = 3 if count <= 9 else 4
                fwd_dist = 145.0 + (i // cols) * 65.0
                side_dist = 0.0 if count == 1 else ((i % cols) - (cols - 1) / 2.0) * 58.0
                up_dist = 90.0
            sx = pos[0] + fwd[0] * fwd_dist + right[0] * side_dist + up[0] * up_dist
            sy = pos[1] + fwd[1] * fwd_dist + right[1] * side_dist + up[1] * up_dist
            sz = pos[2] + fwd[2] * fwd_dist + right[2] * side_dist + up[2] * up_dist

            pbuf = bytearray(0x58)
            struct.pack_into('<Q', pbuf, 0x00, pickup_class)
            struct.pack_into('<4f', pbuf, 0x10, *rot)
            struct.pack_into('<4f', pbuf, 0x20, sx, sy, sz, 0.0)
            struct.pack_into('<4f', pbuf, 0x30, 1.0, 1.0, 1.0, 0.0)
            struct.pack_into('<Q', pbuf, 0x40, item_type_class)
            pbuf[0x48] = 1 if packaged else 0
            pbuf[0x49] = 0
            if not self.tr.write(params_addr, bytes(pbuf)):
                return spawned > 0, t('参数写入失败')

            self.tr.write(mailbox_addr + 0x08, struct.pack('<Q', pc))
            self.tr.write(mailbox_addr + 0x10, struct.pack('<Q', self.spawn_ufunc))
            self.tr.write(mailbox_addr + 0x18, struct.pack('<Q', params_addr))
            self.tr.write(mailbox_addr + 0x20, struct.pack('<Q', self.pe_addr))
            self.tr.write(mailbox_addr + 0x28, struct.pack('<Q', self.orig_tick))
            self.tr.write(mailbox_addr, struct.pack('<i', 1))          # State = 1 待执行

            done = False
            for _ in range(80):                                        # 最多等 800ms
                time.sleep(0.01)
                st = self.tr.read(mailbox_addr, 4)
                if st and struct.unpack('<i', st)[0] == 3:
                    done = True
                    break
            self.tr.write(mailbox_addr, struct.pack('<i', 0))
            if not done:
                return spawned > 0, t('游戏线程没响应（可能停在菜单或暂停了）')
            spawned += 1

        return True, (t('已在面前生成 %d 个') % spawned) if spawned > 1 else t('已在面前生成')

    # -------- 高层封装：按类名刷 --------
    def spawn_by_classname(self, pc, pawn, item_class, packaged=False, count=1, near=False):
        ue = self.ue
        cache = scan_classes(ue, [item_class])
        item_cls = cache.get(item_class, 0)
        if not item_cls:
            return False, t('找不到类 %s（可能名字不对）') % item_class
        cdo = ue.u64(item_cls + OFF_CDO)
        pickup = 0
        if cdo:
            p = ue.prop(cdo, 'PickupActor')
            if p:
                pickup = ue.u64(cdo + p['offset'])
        if not pickup:
            pickup = item_cls
        return self.spawn(pc, pawn, pickup, item_cls, packaged, count, near=near)


# ---------------------------------------------------------------- 物品目录（中文名 → 内部类名）
# 类名来自参考项目 CatalogData.cs（1.47.12.0 已验证）
CATALOG = {
    '资源 / 精炼物': [
        ('化合物', 'Compound_C'),
        ('树脂', 'Resin_C'),
        ('有机物', 'Organic_C'),
        ('粘土', 'Clay_C'),
        ('石英', 'Quartz_C'),
        ('石墨', 'Graphite_C'),
        ('铵', 'Ammonium_C'),
        ('红土', 'Laterite_C'),
        ('孔雀石', 'Malachite_C'),
        ('闪锌矿', 'Sphalerite_C'),
        ('黑钨矿', 'Wolframite_C'),
        ('赤铁矿', 'Hematite_C'),
        ('钛铁矿', 'Titanite_C'),
        ('锂', 'Lithium_C'),
        (' Astronium（稀有矿石）', 'Astronium_C'),
        ('EXO 芯片', 'EXO_Chip_IT_C'),
        ('碳', 'Carbon_C'),
        ('陶瓷', 'Ceramic_C'),
        ('玻璃', 'Glass_C'),
        ('铝', 'Aluminum_C'),
        ('铜', 'Copper_C'),
        ('锌', 'Zinc_C'),
        ('钨', 'Tungsten_C'),
        ('铁', 'Iron_C'),
        ('钛', 'Titanium_C'),
        ('塑料', 'Plastic_C'),
        ('橡胶', 'Rubber_C'),
        ('铝合金', 'AluminumAlloy_C'),
        ('碳化钨', 'TungstenCarbide_C'),
        ('硅胶', 'Silicone_C'),
        ('爆炸粉末', 'ExplosivePowder_C'),
        ('钢', 'Steel_C'),
        ('钛合金', 'TitaniumAlloy_C'),
        ('石墨烯', 'Graphene_C'),
        ('钻石', 'Diamond_C'),
        ('纳米碳合金', 'NanocarbonAlloy_C'),
        ('肼燃料', 'Fuel_C'),
        ('氢气', 'Hydrogen_C'),
        ('氮气', 'Nitrogen_C'),
        ('氩气', 'Argon_C'),
        ('甲烷', 'Methane_C'),
        ('硫', 'Sulfur_C'),
        ('氦气', 'Helium_C'),
    ],
    '装备 / 探索': [
        ('便携式制氧机', 'Oxygenator_T1_C'),
        ('肼喷气背包', 'HydrazineJetpack_IT_C'),
        ('悬浮滑板', 'Hoverboard_IT_C'),
        ('系绳捆', 'TetherBundle_C'),
        ('氧气罐', 'Oxygen_Tank_Small_C'),
        ('工作灯', 'WorkLight_C'),
        ('打包机', 'Repackager_T1_C'),
        ('炸药', 'Dynamite_C'),
        ('信标', 'Beacon_C'),
        ('跳跃推进器', 'ConsumableJumpjet_IT_C'),
    ],
    '地形工具改装': [
        ('钻头改装 3', 'Augment_HardTerrain_3_C'),
        ('加速改装', 'Augment_PerformanceBoost_C'),
        ('加宽改装', 'Augment_BroadBrush_C'),
        ('对齐改装', 'Augment_FixedAlignment_C'),
        ('抑制改装', 'Augment_Inhibitor_C'),
    ],
    '电力 / 电池': [
        ('QT-RTG 小型无限电源', 'RTG_T1_IT_C'),
        ('RTG 中型无限电源', 'RTG_T2_C'),
        ('小型电池', 'Battery_C'),
        ('中型电池', 'Battery_Large_C'),
        ('大型电池', 'Battery_RealLarge_C'),
        ('大型太阳能阵列', 'Solar_Array_T4_C'),
        ('大型风力涡轮机', 'Wind_XL_IT_C'),
    ],
    '储存 / 罐': [
        ('中型储存筒仓（24格）', 'Storage_Tall_T2_T1x24_IT_C'),
        ('大型储存筒仓B（12个T2格）', 'Storage_Tall_T3_T2x12_IT_C'),
        ('中型资源罐（32）', 'MediumResourceCanister_IT_C'),
        ('大型资源罐（400）', 'LargeResourceCanister_IT_C'),
        ('中型气体罐', 'MediumGasCanister_IT_C'),
        ('大型气体罐', 'LargeGasCanister_IT_C'),
    ],
    '机器 / 自动化': [
        ('自动机械臂', 'AutoCraneMedium_IT_C'),
        ('自动提取器', 'ResourceExtractorLarge_IT_C'),
        ('熔炼炉', 'Smelter_C'),
        ('化学实验室', 'ResourceCombiner_IT_C'),
        ('大气冷凝器', 'AtmosphericCondenser_C'),
        ('土壤离心机', 'MineralExtractor_C'),
        ('研究仓', 'Research_Station_C'),
        ('交易平台', 'Trade_Module_C'),
        ('野外庇护所', 'Shelter_T2_IT_C'),
        ('大型打印机', 'BreadboardPrinter_T3_C'),
    ],
    '载具 / 火箭': [
        ('VTOL 垂直起降飞行器', 'VTOL_IT_C'),
        ('大型探测车', 'Rover_XL_C'),
        ('拖拉机', 'RoverT2_C'),
        ('大型穿梭机', 'Shuttle_Large_C'),
        ('肼推进器', 'Thruster_C'),
        ('载具钻头 3 级', 'DrillHead_T2_Strength_3_C'),
        ('铺路机', 'Paver_T2_IT_C'),
        ('轨道引擎', 'RailCar_Engine_ItemType_C'),
    ],
}


def all_class_names():
    return [cls for items in CATALOG.values() for _, cls in items]


if __name__ == '__main__':
    import sys
    import astro_cheats as ac

    name = sys.argv[1] if len(sys.argv) > 1 else 'Oxygenator_T1_C'
    cnt = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    pkg = bool(int(sys.argv[3])) if len(sys.argv) > 3 else False

    ue = ac.connect()
    g = ac.Game(ue)
    if not g.refresh():
        print(t('没进入存档')); sys.exit(1)
    print('pc=%x pawn=%x' % (g.pc, g.pawn))
    s = Spawner(ue)
    t0 = time.time()
    ok, msg = s.spawn_by_classname(g.pc, g.pawn, name, packaged=pkg, count=cnt)
    print(t('结果:'), ok, msg, t('耗时 %.1fs') % (time.time() - t0))
    s.unhook()
    print(t('已还原虚表'))