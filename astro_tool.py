# -*- coding: utf-8 -*-
"""
Astroneer 修改工具（UE4 反射版）v0.2   —— 用法示例
==================================================
    python astro_tool.py                显示状态（字节数 / 氧气 / 生命）
    python astro_tool.py set 500000     把研究字节数设为 500000
    python astro_tool.py add 10000      在当前基础上 +10000 字节
    python astro_tool.py hold 999999    锁住字节数（每秒刷一次，Ctrl+C 停止）

原理：用 UE4 的反射数据（GNames/GWorld/UStruct 属性表）直接找到
       AstroGameState 对象的 CurrentResearchPointBalance(float)。
       —— 这就是“搜索屏幕数字”找不着的原因：它是个浮点数，而且位于 UObject 里。
       （思路参考 GitHub 开源项目 TheDarkGuardian/Astroneer-Trainer）
"""

import sys
import time

import astro_mem_tool as am
from astro_reflect import UE4, module_base


def auto_pid():
    import subprocess
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          "(Get-Process Astro-Win64-Shipping -ErrorAction SilentlyContinue | Select-Object -First 1).Id"],
                         capture_output=True, text=True).stdout.strip()
    if not out:
        raise SystemExit('没找到 Astro-Win64-Shipping 进程，请先进入游戏存档')
    return int(out)


def connect(pid=None):
    if pid is None:
        pid = auto_pid()
    tr = am.Trainer()
    tr.attach(pid)
    ue = UE4(tr, module_base(pid))
    return ue, tr, pid


def get_world(ue):
    w = ue.u64(ue.GWorldPtr)
    return w if w and ue.class_name(w) == 'World' else 0


def balance_addr(ue):
    w = get_world(ue)
    if not w:
        return 0
    p = ue.prop(w, 'GameState')
    if not p:
        return 0
    gs = ue.u64(w + p['offset'])
    if not gs:
        return 0
    bp = ue.prop(gs, 'CurrentResearchPointBalance')
    return (gs + bp['offset']) if bp else 0


def read_pawn(ue):
    """返回 (pawn地址, 字典{氧气%, 生命, 最大生命})"""
    w = get_world(ue)
    if not w:
        return 0, {}
    p = ue.prop(w, 'OwningGameInstance')
    gi = ue.u64(w + p['offset']) if p else 0
    if not gi:
        return 0, {}
    p = ue.prop(gi, 'LocalPlayers')
    if not p:
        return 0, {}
    data = ue.u64(gi + p['offset'])
    cnt = ue.i32(gi + p['offset'] + 8)
    if not data or cnt < 1:
        return 0, {}
    lp = ue.u64(data)
    p = ue.prop(lp, 'PlayerController') if lp else None
    pc = ue.u64(lp + p['offset']) if p else 0
    if not pc:
        return 0, {}
    pawn = 0
    for nm in ('AcknowledgedPawn', 'Pawn'):
        pp = ue.prop(pc, nm)
        if pp and ue.u64(pc + pp['offset']):
            pawn = ue.u64(pc + pp['offset'])
            break
    if not pawn:
        return 0, {}
    out = {}
    op = ue.prop(pawn, 'OxygenLevel')
    if op:
        out['氧气%'] = round(ue.f32(pawn + op['offset']) * 100, 1)
    hp = ue.prop(pawn, 'Health'); mh = ue.prop(pawn, 'MaxHealth')
    if hp:
        out['生命'] = round(ue.f32(pawn + hp['offset']), 1)
    if mh:
        out['最大生命'] = round(ue.f32(pawn + mh['offset']), 1)
    return pawn, out


def status(ue):
    a = balance_addr(ue)
    w = get_world(ue)
    if not w:
        print('当前不在世界里（主菜单 / 加载中）'); return
    line = ['世界: OK']
    if a:
        line.append('研究字节 = %.1f' % ue.f32(a))
    pawn, info = read_pawn(ue)
    if pawn:
        line.append('角色: %s' % info)
    print(' | '.join(line))


def main():
    args = sys.argv[1:]
    ue, tr, pid = connect()
    print('已连接 PID', pid, '(模块基址 0x%X)' % ue.base)
    if not args:
        status(ue); return
    cmd = args[0].lower()
    a = balance_addr(ue)
    if not a:
        raise SystemExit('没找到 GameState 的 CurrentResearchPointBalance（可能不在存档里）')
    if cmd == 'set' and len(args) > 1:
        ue.wf32(a, float(args[1]))
        print('已设置研究字节 = %.1f' % ue.f32(a))
    elif cmd == 'add' and len(args) > 1:
        cur = ue.f32(a); ue.wf32(a, cur + float(args[1]))
        print('%.1f -> %.1f' % (cur, ue.f32(a)))
    elif cmd == 'hold':
        val = float(args[1]) if len(args) > 1 else 999999.0
        print('锁定字节数 = %.0f  （Ctrl+C 停止）' % val)
        try:
            while True:
                if balance_addr(ue) and ue.f32(a) < val:
                    ue.wf32(a, val)
                time.sleep(1)
        except KeyboardInterrupt:
            print('已停止')
    else:
        print('未知命令:', args); status(ue)


if __name__ == '__main__':
    main()