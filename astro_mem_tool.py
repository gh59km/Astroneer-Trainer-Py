# -*- coding: utf-8 -*-
"""
Astroneer 自制内存修改工具（原型 v0.1）
==========================================
仅使用 Python 标准库 ctypes（Win32 API），Windows 10/11 自带 Python 即可运行。
需要以“管理员身份”运行（否则可能打不开游戏进程）。

用法：
    python astro_mem_tool.py
按菜单输入数字即可：先选进程 -> 扫描一个数值 -> 在游戏里让数值变化 -> 用“筛选”
缩小范围 -> 改写数值。

支持的数据类型：int32（4字节整数，如 字节数）、float（4字节浮点，如 氧气）。
"""

import ctypes
from ctypes import wintypes as w
import struct

k32 = ctypes.WinDLL('kernel32', use_last_error=True)

PROCESS_ALL_ACCESS = 0x1F0FFF
MEM_COMMIT = 0x1000
MEM_PRIVATE = 0x20000
PAGE_READABLE = (0x02, 0x04, 0x08, 0x20, 0x40, 0x80)
PAGE_GUARD = 0x100
PAGE_NOACCESS = 0x01

k32.OpenProcess.restype = w.HANDLE
k32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k32.ReadProcessMemory.restype = w.BOOL
k32.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = w.BOOL
k32.WriteProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                   ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]


class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p),
                ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', w.DWORD),
                ('PartitionId', w.WORD),
                ('RegionSize', ctypes.c_size_t),
                ('State', w.DWORD),
                ('Protect', w.DWORD),
                ('Type', w.DWORD)]


class Trainer:
    def __init__(self):
        self.h = None
        self.pid = None
        self.dtype = None          # 'int' or 'float'
        self.candidates = []       # list of addresses (int)

    # ---------- process ----------
    def find_processes(self, name_part='Astro'):
        import subprocess
        out = subprocess.check_output(
            ['powershell', '-NoProfile', '-Command',
             "Get-Process | Where-Object { $_.ProcessName -like '*%s*' } | "
             "ForEach-Object { \"$($_.Id)|$($_.ProcessName)|$([int]($_.WorkingSet64/1MB))\" }" % name_part],
            creationflags=0x08000000).decode('utf-8', 'ignore')
        rows = [l.strip().split('|') for l in out.splitlines() if '|' in l]
        return rows

    def attach(self, pid):
        self.h = k32.OpenProcess(PROCESS_ALL_ACCESS, False, int(pid))
        if not self.h:
            raise OSError('OpenProcess 失败，错误码 %d（请用管理员身份运行）' % ctypes.get_last_error())
        self.pid = int(pid)
        self.candidates = []

    # ---------- memory helpers ----------
    def read(self, addr, size):
        buf = ctypes.create_string_buffer(size)
        got = ctypes.c_size_t(0)
        ok = k32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), buf, size, ctypes.byref(got))
        if not ok or got.value != size:
            return None
        return buf.raw

    def write(self, addr, data):
        got = ctypes.c_size_t(0)
        buf = ctypes.create_string_buffer(data, len(data))
        ok = k32.WriteProcessMemory(self.h, ctypes.c_void_p(addr), buf, len(data), ctypes.byref(got))
        return bool(ok)

    def regions(self):
        addr = 0
        mbi = MBI()
        while addr < 0x7FFFFFFF0000:
            if not k32.VirtualQueryEx(self.h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
                break
            base = mbi.BaseAddress or 0
            size = mbi.RegionSize or 0
            if (mbi.State == MEM_COMMIT and mbi.Type == MEM_PRIVATE
                    and (mbi.Protect & 0xFF) in PAGE_READABLE
                    and not (mbi.Protect & (PAGE_GUARD | PAGE_NOACCESS))):
                yield base, size
            addr = base + size

    # ---------- scan ----------
    def _pack(self, v):
        return struct.pack('<i' if self.dtype == 'int' else '<f', v)

    def _unpack(self, b, off):
        return struct.unpack_from('<i' if self.dtype == 'int' else '<f', b, off)[0]

    def first_scan(self, value, dtype):
        self.dtype = dtype
        pat = self._pack(value)
        self.candidates = []
        step = 8 * 1024 * 1024
        for base, size in self.regions():
            off = 0
            while off < size:
                n = min(step, size - off)
                data = self.read(base + off, n)
                if data:
                    start = 0
                    while True:
                        i = data.find(pat, start)
                        if i < 0:
                            break
                        self.candidates.append(base + off + i)
                        start = i + 1
                off += n
        return len(self.candidates)

    def next_scan(self, value=None, mode='eq'):
        """mode: eq / ne / gt / lt"""
        out = []
        for a in self.candidates:
            d = self.read(a, 4)
            if not d:
                continue
            v = struct.unpack('<i' if self.dtype == 'int' else '<f', d)[0]
            ok = {'eq': v == value, 'ne': v != value, 'gt': v > value, 'lt': v < value}[mode]
            if ok:
                out.append(a)
        self.candidates = out
        return len(out)

    def read_val(self, addr):
        d = self.read(addr, 4)
        if not d:
            return None
        return struct.unpack('<i' if self.dtype == 'int' else '<f', d)[0]


def main():
    t = Trainer()
    print('=' * 60)
    print('Astroneer 自制内存修改工具 v0.1  (hack: 自己动手版)')
    print('=' * 60)

    rows = t.find_processes()
    if not rows:
        print('没找到名字含 "Astro" 的进程，请先启动游戏。')
        return
    for r in rows:
        print('  PID %s  %s  (%s MB)' % (r[0], r[1], r[2]))
    pid = input('输入要附加的 PID（回车默认第一个）: ').strip() or rows[0][0]
    t.attach(pid)
    print('已附加到 PID %s' % pid)

    while True:
        print('\n---- 菜单 ----')
        print('1) 首次扫描（输入一个现在屏幕/游戏里看到的数值）')
        print('2) 筛选：等于 / 不等于 / 大于 / 小于 某个值')
        print('3) 列出候选地址（默认前 30 个）')
        print('4) 把某个地址的数值改成新值')
        print('5) 退出')
        c = input('选择: ').strip()
        if c == '1':
            v = input('数值（如字节数，填整数；要扫浮点请先输入 f 再回车再填数）: ').strip()
            if v == 'f':
                v = float(input('浮点数值: ').strip()); dt = 'float'
            else:
                v = int(v); dt = 'int'
            n = t.first_scan(v, dt)
            print('扫描完成，命中 %d 个地址' % n)
        elif c == '2':
            if not t.candidates:
                print('请先做一次首次扫描'); continue
            op = input('筛选条件 eq/ne/gt/lt（默认 eq）: ').strip() or 'eq'
            v = input('比较值: ').strip()
            v = float(v) if t.dtype == 'float' else int(v)
            n = t.next_scan(v, op)
            print('筛选后剩 %d 个地址' % n)
        elif c == '3':
            for i, a in enumerate(t.candidates[:30]):
                print('  [%d] 0x%X  =  %s' % (i, a, t.read_val(a)))
            print('（共 %d 个）' % len(t.candidates))
        elif c == '4':
            if not t.candidates:
                print('没有候选地址'); continue
            idx = int(input('地址序号（第 3 项里显示的 [n]）: ').strip())
            addr = t.candidates[idx]
            print('原值 =', t.read_val(addr))
            nv = input('新值: ').strip()
            nv = float(nv) if t.dtype == 'float' else int(nv)
            ok = t.write(addr, struct.pack('<i' if t.dtype == 'int' else '<f', nv))
            print('写入%s，现值 = %s' % ('成功' if ok else '失败', t.read_val(addr)))
        elif c == '5':
            break
        else:
            print('未知选项')


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\n已退出')