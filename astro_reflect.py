# -*- coding: utf-8 -*-
"""
Astroneer UE4 反射型修改工具 (v0.2)
====================================
思路参考开源项目 TheDarkGuardian/Astroneer-Trainer（C#）中的 UE4Reflection：
不靠“搜索屏幕数字”，而是直接读 Unreal Engine 4 运行时反射数据：
    GNames(FNamePool) / GWorld / GObjects  ->  UStruct 属性表  ->  直接定位到
    AstroGameState 对象的 CurrentResearchPointBalance （浮点型“研究字节”）

已验证适用于 Astroneer 1.47.12.0 Steam 版 (Astro-Win64-Shipping.exe)。
先用 py script：  python astro_reflect.py
"""

import ctypes
import struct
from ctypes import wintypes as w

import astro_mem_tool as am

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)

k32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k32.OpenProcess.restype = w.HANDLE
psapi.EnumProcessModulesEx.argtypes = [w.HANDLE, ctypes.POINTER(w.HMODULE), w.DWORD, ctypes.POINTER(w.DWORD), w.DWORD]
psapi.EnumProcessModulesEx.restype = w.BOOL
psapi.GetModuleFileNameExW.argtypes = [w.HANDLE, w.HMODULE, w.LPWSTR, w.DWORD]
psapi.GetModuleFileNameExW.restype = w.DWORD
psapi.GetModuleInformation.argtypes = [w.HANDLE, w.HMODULE, ctypes.c_void_p, w.DWORD]
psapi.GetModuleInformation.restype = w.BOOL

# ---- 与 TheDarkGuardian/Astroneer-Trainer 中相同的 1.47.12.0 校验 RVA ----
RVA_GNNames = 0x0660E1C0
RVA_GWorld = 0x06791A18
RVA_GObjects = 0x0664A9F0

# ---- UE4 结构体偏移（该开源项目实测值） ----
OFF_UObjectClass = 0x10
OFF_UObjectName = 0x18
OFF_UStructSuper = 0x40
OFF_UStructChildProps = 0x50
OFF_FFieldNext = 0x20
OFF_FFieldName = 0x28
OFF_FFieldClass = 0x08
OFF_FPropertyOffset = 0x4C


class MODULEINFO(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', w.DWORD), ('EntryPoint', ctypes.c_void_p)]


def module_base(pid, exe_name='Astro-Win64-Shipping.exe'):
    h = k32.OpenProcess(0x0410, False, pid)  # QUERY_INFORMATION|VM_READ
    if not h:
        raise OSError('OpenProcess 失败: %d' % ctypes.get_last_error())
    arr = (w.HMODULE * 1024)()
    need = w.DWORD()
    ok = psapi.EnumProcessModulesEx(h, arr, ctypes.sizeof(arr), ctypes.byref(need), 0x03)
    if not ok:
        raise OSError('EnumProcessModulesEx 失败: %d' % ctypes.get_last_error())
    n = need.value // ctypes.sizeof(w.HMODULE)
    for i in range(n):
        buf = ctypes.create_unicode_buffer(520)
        psapi.GetModuleFileNameExW(h, arr[i], buf, 520)
        if buf.value.lower().endswith(exe_name.lower()):
            mi = MODULEINFO()
            psapi.GetModuleInformation(h, arr[i], ctypes.byref(mi), ctypes.sizeof(mi))
            return mi.lpBaseOfDll or 0
    raise OSError('找不到模块 ' + exe_name)


class UE4:
    def __init__(self, tr, base):
        self.t = tr
        self.base = base
        self.GNames = base + RVA_GNNames
        self.GWorldPtr = base + RVA_GWorld
        self.GObjects = base + RVA_GObjects
        self._names = {}
        self._props = {}

    # ---------- primitives ----------
    def u8(self, a):
        d = self.t.read(a, 1); return d[0] if d else 0

    def u16(self, a):
        d = self.t.read(a, 2); return struct.unpack('<H', d)[0] if d else 0

    def i32(self, a):
        d = self.t.read(a, 4); return struct.unpack('<i', d)[0] if d else 0

    def u32(self, a):
        d = self.t.read(a, 4); return struct.unpack('<I', d)[0] if d else 0

    def u64(self, a):
        d = self.t.read(a, 8); return struct.unpack('<Q', d)[0] if d else 0

    def f32(self, a):
        d = self.t.read(a, 4); return struct.unpack('<f', d)[0] if d else 0.0

    def wf32(self, a, v):
        return self.t.write(a, struct.pack('<f', v))

    # ---------- FName / object ----------
    def fname(self, idx):
        if idx in self._names:
            return self._names[idx]
        chunk = idx >> 16
        off = (idx & 0xFFFF) * 2
        cp = self.u64(self.GNames + 0x10 + chunk * 8)
        s = ''
        if cp and 0x10000 < cp < 0x00007FFFFFFFFFFF:
            hdr = self.u16(cp + off)
            wide = hdr & 1
            ln = hdr >> 6
            if 0 < ln <= 512:
                raw = self.t.read(cp + off + 2, ln * 2 if wide else ln)
                if raw:
                    s = raw.decode('utf-16-le' if wide else 'latin1', 'ignore')
        self._names[idx] = s
        return s

    def obj_name(self, obj):
        return self.fname(self.u32(obj + OFF_UObjectName))

    def class_name(self, obj):
        cls = self.u64(obj + OFF_UObjectClass)
        return self.fname(self.u32(cls + OFF_UObjectName)) if cls else ''

    # ---------- property table ----------
    def props(self, uclass):
        if uclass in self._props:
            return self._props[uclass]
        out = {}
        cls = uclass
        guard = 0
        while cls and guard < 32:
            guard += 1
            field = self.u64(cls + OFF_UStructChildProps)
            g2 = 0
            while field and g2 < 4096:
                g2 += 1
                name = self.fname(self.u32(field + OFF_FFieldName))
                if name and name not in out:
                    fc = self.u64(field + OFF_FFieldClass)
                    tname = self.fname(self.u32(fc)) if fc else ''
                    info = {'type': tname, 'offset': self.i32(field + OFF_FPropertyOffset), 'boff': 0, 'bmask': 1}
                    if tname == 'BoolProperty':
                        info['boff'] = self.u8(field + 0x79)
                        info['bmask'] = self.u8(field + 0x7A)
                    elif tname == 'StructProperty':
                        info['struct'] = self.u64(field + 0x78)
                    out[name] = info
                field = self.u64(field + OFF_FFieldNext)
            cls = self.u64(cls + OFF_UStructSuper)
        self._props[uclass] = out
        return out

    def prop(self, obj, name):
        cls = self.u64(obj + OFF_UObjectClass)
        if not cls:
            return None
        return self.props(cls).get(name)

    def struct_field_offset(self, obj, struct_prop, field_name):
        """结构体属性（StructProperty）里某个字段的偏移 = 结构体属性偏移 + 字段偏移。"""
        p = self.prop(obj, struct_prop)
        if not p:
            return None
        sp = p.get('struct') or 0
        if not sp:
            return None
        fields = self.props(sp)
        f = fields.get(field_name)
        if not f:
            return None
        return p['offset'] + f['offset']

    def field_ptr(self, obj, struct_prop, field_name):
        off = self.struct_field_offset(obj, struct_prop, field_name)
        return (obj + off) if off is not None else None

    # ---------- 属性读写快捷方法 ----------
    def read_obj(self, obj, name):
        p = self.prop(obj, name)
        return self.u64(obj + p['offset']) if p else 0

    def f32p(self, obj, name, default=0.0):
        p = self.prop(obj, name)
        return self.f32(obj + p['offset']) if p else default

    def wf32p(self, obj, name, val):
        p = self.prop(obj, name)
        return self.wf32(obj + p['offset'], val) if p else False

    def i32p(self, obj, name, default=0):
        p = self.prop(obj, name)
        return self.i32(obj + p['offset']) if p else default

    def wi32p(self, obj, name, val):
        p = self.prop(obj, name)
        return self.t.write(obj + p['offset'], struct.pack('<i', val)) if p else False

    def read_boolp(self, obj, name):
        p = self.prop(obj, name)
        if not p:
            return None
        return bool(self.u8(obj + p['offset'] + p.get('boff', 0)) & p.get('bmask', 1))

    def write_boolp(self, obj, name, val):
        p = self.prop(obj, name)
        if not p:
            return False
        addr = obj + p['offset'] + p.get('boff', 0)
        mask = p.get('bmask', 1)
        cur = self.u8(addr)
        new = (cur | mask) if val else (cur & (~mask & 0xFF))
        return self.t.write(addr, bytes([new]))

    # ---------- validation ----------
    def validate(self):
        ok_names = 0 < self.GNames < 0x7FFFFFFFFFFF
        world = self.u64(self.GWorldPtr)
        return {'GNames': hex(self.GNames), 'GWorldPtr': hex(self.GWorldPtr),
                'GObjects': hex(self.GObjects), 'world': hex(world),
                'world_class': self.class_name(world) if world else ''}


def main():
    # PID 从命令行参数读，或用当前 Astro 进程
    import sys
    pid = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if pid is None:
        import subprocess
        out = subprocess.run(['powershell', '-NoProfile', '-Command',
                              "(Get-Process Astro-Win64-Shipping -ErrorAction SilentlyContinue | Select-Object -First 1).Id"],
                             capture_output=True, text=True).stdout.strip()
        pid = int(out)
    tr = am.Trainer(); tr.attach(pid)
    base = module_base(pid)
    ue = UE4(tr, base)
    print('module base:', hex(base))
    info = ue.validate()
    print(info)

    world = ue.u64(ue.GWorldPtr)
    if not world:
        print('GWorld 为空（可能还在主菜单/加载中）'); return
    p = ue.prop(world, 'GameState')
    if not p:
        print('World 上没有 GameState 属性'); return
    gs = ue.u64(world + p['offset'])
    print('GameState ptr:', hex(gs), 'class:', ue.class_name(gs))
    bp = ue.prop(gs, 'CurrentResearchPointBalance')
    if not bp:
        print('没有 CurrentResearchPointBalance 属性'); return
    baddr = gs + bp['offset']
    print('CurrentResearchPointBalance @', hex(baddr), ' type', bp['type'], ' value =', ue.f32(baddr))

    # 交互：改字节数
    if len(sys.argv) > 2:
        newv = float(sys.argv[2])
        print('写入', newv, '->', ue.wf32(baddr, newv), 'now', ue.f32(baddr))


if __name__ == '__main__':
    main()