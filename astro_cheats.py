# -*- coding: utf-8 -*-
"""
Astroneer 全功能修改器（UE4 反射版 v0.3）
==========================================
用法（游戏里开着存档时运行；Ctrl+C 停止并还原）：

  python astro_cheats.py god oxygen power nofall craft
       god      无限生命/无敌（bInvincible + 生命回满）
       oxygen   无限氧气（bFreeOxygen + OxygenLevel=1）
       power    无限能量（电池 bFreePower + 电量回满 + 变形枪不耗电）
       nofall   无摔落伤害
       craft    免费+快速背包打印（RequireResources=false / RequiresPower=false / PrintSpeed=5）
       terrain  快速地形工具（可写 terrain=3 brush=2 range=2）
  python astro_cheats.py jump=3 speed=3 gravity=0.4 gamespeed=2 light=2
       jump=倍率    超级跳（1~5）
       speed=倍率   超级速度（1~6）
       gravity=倍率 低重力（0.05~2）
       gamespeed=倍率 游戏速度（0.2~5）
       light=倍率   灯光强度（0.25~10）
       bytes=数值   锁住研究字节（低于该值就补上）

  例：python astro_cheats.py god oxygen power nofall craft terrain gamespeed=2
"""

import sys
import time

import astro_extra as ex
import astro_mem_tool as am
from astro_reflect import UE4, module_base
from astro_i18n import t

_DEFAULT_WS = None


def _get_ws():
    global _DEFAULT_WS
    if _DEFAULT_WS is None:
        _DEFAULT_WS = ex.WorldScan()
    return _DEFAULT_WS

# 默认值（来自参考项目的实测常量）
DEF_MAX_SPEED = 850.0
DEF_MAX_ACCEL = 5000.0
DEF_SPRINT = 1.6
DEF_JUMP = 900.0
DEF_GRAVITY = 10.0
DEF_MIN_FALL = 1650.0
DEF_MAX_FALL = 2950.0
DEF_DIG = 0.5
DEF_BRUSH = 350.0
DEF_RANGE = 3500.0
DEF_LOW_POWER = 0.62
DEF_LIGHT = 1.5
DEF_SPOT_ATT = 5500.0
DEF_PRINT_SPEED = 0.25


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


class Game:
    """每 tick 重新解析一遍 GWorld → World → GameState / WorldSettings / Pawn / 背包… 指针"""

    def __init__(self, ue):
        self.ue = ue
        self.world = self.gs = self.ws = self.pawn = self.mc = 0
        self.pc = self.bp = self.bpow = self.bpr = self.deform = self.dpower = self.spot = 0
        self.ok = False
        self._t = 0.0

    def refresh(self):
        ue = self.ue
        w = ue.u64(ue.GWorldPtr)
        now = time.time()
        # 性能优化：世界没变、指针已解析过 → 1 秒内直接复用（只花 1 次读内存）
        if w and w == self.world and self.ok and now - self._t < 1.0:
            return True
        if not w or ue.class_name(w) != 'World':
            self.ok = False
            return False
        self.world = w
        self.gs = ue.read_obj(w, 'GameState')
        pl = ue.read_obj(w, 'PersistentLevel')
        self.ws = ue.read_obj(pl, 'WorldSettings') if pl else 0

        gi = ue.read_obj(w, 'OwningGameInstance')
        lp = 0
        if gi:
            p = ue.prop(gi, 'LocalPlayers')
            if p:
                data = ue.u64(gi + p['offset'])
                cnt = ue.i32(gi + p['offset'] + 8)
                if data and cnt >= 1:
                    lp = ue.u64(data)
        self.pc = ue.read_obj(lp, 'PlayerController') if lp else 0
        pawn = 0
        if self.pc:
            pawn = ue.read_obj(self.pc, 'AcknowledgedPawn') or ue.read_obj(self.pc, 'Pawn')
        self.pawn = pawn
        if not pawn:
            self.ok = False
            return False

        self.mc = ue.read_obj(pawn, 'AstroMovementComponent')
        self.spot = ue.read_obj(pawn, 'SpotLight')
        bpc = ue.read_obj(pawn, 'backpackChildActorComponent')
        bp = ue.read_obj(bpc, 'ChildActor') if bpc else 0
        if not bp and self.pc:
            cv = ue.read_obj(self.pc, 'ControlledVehicle')
            if cv and 'Backpack' in ue.class_name(cv):
                bp = cv
        self.bp = bp
        if bp:
            self.bpow = ue.read_obj(bp, 'Power Battery')
            self.bpr = ue.read_obj(bp, 'printer')
            self.deform = ue.read_obj(bp, 'Deform Tool')
        if not self.deform and self.pc:
            self.deform = ue.read_obj(self.pc, 'DeformToolEventsAreBoundTo')
        self.dpower = ue.read_obj(self.deform, 'PowerComponent') if self.deform else 0
        self.ok = True
        self._t = now
        return True


def free_power(ue, comp, enable):
    """ApplyFreePowerToComponent: Enabled 属性所在字节 bit 0x80 = bFreePower"""
    if not comp:
        return
    p = ue.prop(comp, 'Enabled')
    if not p:
        return
    addr = comp + p['offset'] + p.get('boff', 0)

    def bit(a, mask, on):
        cur = ue.u8(a)
        new = (cur | mask) if on else (cur & (~mask & 0xFF))
        ue.t.write(a, bytes([new]))

    bit(addr, 0x80, enable)
    if enable:
        cap = ue.f32p(comp, 'StorageCapacity', 0.0)
        if cap > 0:
            ue.wf32p(comp, 'CurrentCharge', cap)
            bit(addr + 1, 0x01, True)
        ue.wf32p(comp, 'CurrentAvailablePower', 1000.0)


def apply_once(ue, g, opt, ws=None):
    p = g.pawn
    if not p or not g.ok:
        return
    if ws is None:
        ws = _get_ws()
    # 1) 无敌 / 无限生命
    if opt.get('god'):
        ue.write_boolp(p, 'bInvincible', True)
        ue.write_boolp(p, 'bIsImmuneToDamage', True)
        ue.write_boolp(p, 'bCanBeDamaged', False)
        mh = ue.f32p(p, 'MaxHealth', 1.0)
        if mh <= 0:
            mh = 1.0
        ue.wf32p(p, 'Health', mh)
    # 2) 无限氧气
    if opt.get('oxygen'):
        ue.write_boolp(p, 'bFreeOxygen', True)
        ue.write_boolp(p, 'bIsSuffocating', False)
        ue.wf32p(p, 'OxygenLevel', 1.0)
        ue.wf32p(p, 'OxygenUseMultiplier', 0.0)
    # 3) 无限能量
    if opt.get('power'):
        ue.write_boolp(p, 'bIsPowered', True)
        free_power(ue, g.bpow, True)
        free_power(ue, g.dpower, True)
        if g.deform:
            ue.write_boolp(g.deform, 'bDeformationFullPower', True)
            ue.wf32p(g.deform, 'LowPowerMultiplier', 1.0)
    # 4) 移动组件：无摔伤 / 超级跳 / 超级速度 / 低重力
    if g.mc:
        if opt.get('nofall'):
            ue.wf32p(g.mc, 'MinFallingDamageVelocity', 999999.0)
            ue.wf32p(g.mc, 'MaxFallingDamageVelocity', 2000000.0)
        if opt.get('jump'):
            ue.wf32p(g.mc, 'JumpVerticalImpulse', DEF_JUMP * clamp(opt['jump'], 1.0, 20.0))
        if opt.get('speed'):
            m = clamp(opt['speed'], 1.0, 20.0)
            ue.wf32p(g.mc, 'MaxSpeed', DEF_MAX_SPEED * m)
            ue.wf32p(g.mc, 'MaxAcceleration', DEF_MAX_ACCEL * m)
            ue.wf32p(g.mc, 'SprintMultiplier', DEF_SPRINT * clamp(m, 1.0, 20.0))
        if opt.get('gravity'):
            ue.wf32p(g.mc, 'Gravity', DEF_GRAVITY * clamp(opt['gravity'], 0.05, 20.0))
    # 5) 游戏速度（WorldSettings.TimeDilation）
    if opt.get('gamespeed') and g.ws:
        ue.wf32p(g.ws, 'TimeDilation', clamp(opt['gamespeed'], 0.2, 20.0))
    # 6) 快速地形工具
    if g.deform and (opt.get('terrain') or opt.get('brush') or opt.get('range')):
        if opt.get('terrain'):
            ue.wf32p(g.deform, 'BaseDeformationItensity', DEF_DIG * clamp(opt['terrain'], 1.0, 20.0))
        if opt.get('brush'):
            ue.wf32p(g.deform, 'BaseBrushDeformationScale', DEF_BRUSH * clamp(opt['brush'], 0.5, 20.0))
        if opt.get('range'):
            ue.wf32p(g.deform, 'ToolRange', DEF_RANGE * clamp(opt['range'], 1.0, 20.0))
        ue.write_boolp(g.deform, 'bDeformationFullPower', True)
        ue.wf32p(g.deform, 'LowPowerMultiplier', 1.0)
    # 7) 免费+快速背包打印（=任意图纸零材料直接打印，包括便携式制氧机）
    if opt.get('craft') and g.bpr:
        ue.write_boolp(g.bpr, 'RequireResources', False)
        ue.write_boolp(g.bpr, 'RequiresPower', False)
        ue.wf32p(g.bpr, 'PrintSpeed', 5.0)
    # 8) 灯光强度
    if opt.get('light'):
        mult = clamp(opt['light'], 0.25, 20.0)
        ue.wf32p(p, 'LightIntensity', DEF_LIGHT * mult)
        if g.spot:
            ue.wf32p(g.spot, 'Intensity', DEF_LIGHT * mult)
            ue.wf32p(g.spot, 'AttenuationRadius', DEF_SPOT_ATT * min(mult, 4.0))
    # 9) 锁研究字节
    if opt.get('bytes') and g.gs:
        bp = ue.prop(g.gs, 'CurrentResearchPointBalance')
        if bp:
            addr = g.gs + bp['offset']
            cur = ue.f32(addr)
            if cur < opt['bytes'] - 0.5:
                ue.wf32(addr, float(opt['bytes']))
    # 10) 自动回氧 / 回电（低于 35% 时补满；不动任何属性标志）
    if opt.get('autofill'):
        ox = ue.f32p(p, 'OxygenLevel', 1.0)
        if 0.0 <= ox < 0.35:
            ue.wf32p(p, 'OxygenLevel', 1.0)
        if g.bpow:
            cap = ue.f32p(g.bpow, 'StorageCapacity', 0.0)
            if cap > 0:
                cur = ue.f32p(g.bpow, 'CurrentCharge', 0.0)
                if cur < cap * 0.35:
                    ue.wf32p(g.bpow, 'CurrentCharge', cap)
        if g.dpower:
            cap = ue.f32p(g.dpower, 'StorageCapacity', 0.0)
            if cap > 0:
                cur = ue.f32p(g.dpower, 'CurrentCharge', 0.0)
                if cur < cap * 0.35:
                    ue.wf32p(g.dpower, 'CurrentCharge', cap)
    # 11) 传送（把角色写回保存的坐标）
    if opt.get('tp'):
        ex.set_pos(ue, g, opt['tp'])
    # 12) 扩展功能：喷气燃料 / 地形硬度 / 全部打印机 / 氧气倍率 / 白天 / 风暴 / 解锁 / 滑板电源
    if any(opt.get(k) for k in ex.EXTRA_KEYS):
        ex.apply_extra(ue, g, opt, ws)


def restore(ue, g, opt, ws=None):
    """Ctrl+C 时把改过的属性尽量还原成默认值"""
    p = g.pawn
    if not p or not g.ok:
        return
    if ws is None:
        ws = _get_ws()
    try:
        if opt.get('god'):
            ue.write_boolp(p, 'bInvincible', False)
            ue.write_boolp(p, 'bIsImmuneToDamage', False)
            ue.write_boolp(p, 'bCanBeDamaged', True)
        if opt.get('oxygen'):
            ue.write_boolp(p, 'bFreeOxygen', False)
            ue.wf32p(p, 'OxygenUseMultiplier', 1.0)
        if opt.get('power'):
            free_power(ue, g.bpow, False)
            free_power(ue, g.dpower, False)
        if g.mc:
            if opt.get('nofall'):
                ue.wf32p(g.mc, 'MinFallingDamageVelocity', DEF_MIN_FALL)
                ue.wf32p(g.mc, 'MaxFallingDamageVelocity', DEF_MAX_FALL)
            if opt.get('jump'):
                ue.wf32p(g.mc, 'JumpVerticalImpulse', DEF_JUMP)
            if opt.get('speed'):
                ue.wf32p(g.mc, 'MaxSpeed', DEF_MAX_SPEED)
                ue.wf32p(g.mc, 'MaxAcceleration', DEF_MAX_ACCEL)
                ue.wf32p(g.mc, 'SprintMultiplier', DEF_SPRINT)
            if opt.get('gravity'):
                ue.wf32p(g.mc, 'Gravity', DEF_GRAVITY)
        if opt.get('gamespeed') and g.ws:
            ue.wf32p(g.ws, 'TimeDilation', 1.0)
        if g.deform and (opt.get('terrain') or opt.get('brush') or opt.get('range')):
            ue.wf32p(g.deform, 'BaseDeformationItensity', DEF_DIG)
            ue.wf32p(g.deform, 'BaseBrushDeformationScale', DEF_BRUSH)
            ue.wf32p(g.deform, 'ToolRange', DEF_RANGE)
        if opt.get('craft') and g.bpr:
            ue.write_boolp(g.bpr, 'RequireResources', True)
            ue.write_boolp(g.bpr, 'RequiresPower', True)
            ue.wf32p(g.bpr, 'PrintSpeed', DEF_PRINT_SPEED)
        if opt.get('light'):
            ue.wf32p(p, 'LightIntensity', DEF_LIGHT)
            if g.spot:
                ue.wf32p(g.spot, 'Intensity', DEF_LIGHT)
                ue.wf32p(g.spot, 'AttenuationRadius', DEF_SPOT_ATT)
        if any(opt.get(k) for k in ex.EXTRA_KEYS):
            ex.restore_extra(ue, g, opt, ws)
    except Exception as e:
        print(t('还原时出错:'), e)


def auto_pid():
    import subprocess
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          "(Get-Process Astro-Win64-Shipping -ErrorAction SilentlyContinue | Select-Object -First 1).Id"],
                         capture_output=True, text=True).stdout.strip()
    if not out:
        raise SystemExit(t('没找到 Astro-Win64-Shipping 进程'))
    return int(out)


def connect(pid=None):
    if pid is None:
        pid = auto_pid()
    tr = am.Trainer()
    tr.attach(pid)
    return UE4(tr, module_base(pid))


def parse_args(argv):
    opt = {}
    for a in argv:
        if '=' in a:
            k, v = a.split('=', 1)
            try:
                opt[k.lower()] = float(v)
            except ValueError:
                print(t('看不懂的参数:'), a)
        else:
            opt[a.lower()] = True
    return opt


def main():
    opt = parse_args(sys.argv[1:])
    ue = connect()
    g = Game(ue)
    if not g.refresh():
        print(t('没进入存档，或找不到 World/Pawn')); return
    print(t('已连接。启用：'), ', '.join(k for k in opt) or t('(无)'))
    try:
        while True:
            g.refresh()
            apply_once(ue, g, opt)
            time.sleep(0.25)
    except KeyboardInterrupt:
        print(t('\n停止，还原默认值…'))
        g.refresh()
        restore(ue, g, opt)
        print(t('完成'))


if __name__ == '__main__':
    main()