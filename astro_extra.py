# -*- coding: utf-8 -*-
"""
Astroneer 修改器扩展功能 v2.2
=============================
  jetpack      无限喷气背包 / 推进器 / 载具燃料（FuelConsumerComponent 消耗率清零 + 补满燃料格 + IsFuelFreeCreative 补丁）
  hardness     无视地形硬度（DeformTool.RepAugmentState.AugmentedHardnessTier = 10 + 创意模式标志）
  worldprint   全部打印机免费 + 秒造（场景里所有 PrinterComponent）
  oxygenuse    氧气消耗倍率（OxygenUseMultiplier）
  day          永久白天（Sun.FreezeOrbit + DayTimeBias 调回正午）
  storm        关闭风暴（GameState.StormsEnabled = False）
  unlock       解锁全部图纸（UnlockedItemTypes ← KnownItemTypes，远程分配新数组）
  power        无限能量扩展：悬浮滑板等 Hoverboard 的 PowerComponent 也变成免费电力
  topup_all_items()  一键补满资源格
  get_pos / set_pos / fly_up  读取 / 写入角色坐标（传送用）

数值/偏移来自开源项目 TheDarkGuardian/Astroneer-Trainer（1.47.12.0 已校验）+ 本机实测。
"""

import ctypes
import math
import struct
import threading
import time
from ctypes import wintypes as w

import astro_spawn as sp
from astro_i18n import t

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.VirtualProtectEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_size_t, w.DWORD, ctypes.POINTER(w.DWORD)]
k32.VirtualProtectEx.restype = w.BOOL
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_size_t, w.DWORD, w.DWORD]
k32.VirtualFreeEx.restype = w.BOOL
k32.VirtualFreeEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_size_t, w.DWORD]

FULL_UNIT = 138600            # 1.0 容量 = 138600 单位
RVA_FUEL_FREE = 0x0193E700    # AstroGameState::IsFuelFreeCreative（1.47.12.0）
C2W_TRANS = 0x1E0             # RootComponent + 0x1E0 = ComponentToWorld.Translation（实测）

EXTRA_KEYS = ('jetpack', 'hardness', 'worldprint', 'oxygenuse', 'day', 'storm', 'unlock', 'power',
              'machine', 'research_rate', 'solar_mult', 'wind_max', 'jet_thrust', 'creative_all',
              'flight', 'veh_speed')

# 载具类名（载具速度倍率：改它们的 PhysicsMovementComponent.MaxSpeed）
VEHICLE_SPEED_CLASSES = ('Rover_C', 'RoverT2_C', 'Rover_Large_C', 'Rover_XL_C', 'VTOL_C',
                         'Shuttle_Small_C', 'Shuttle_Medium_C', 'Shuttle_Large_C', 'Trailer_C')

# 喷气背包推力/速度字段（JetpackMovementOverrideComponent，实测 1.47.12.0）
JET_FIELDS = ('AllJetpacksThrustVertical', 'SingleJetpackThrustVertical',
              'AllJetpacksThrustForward', 'SingleJetpackThrustForward', 'BonusHoverboardThrustForward',
              'AllJetpacksVerticalSpeedScalar', 'SingleJetpackVerticalSpeedScalar',
              'AllJetpacksForwardSpeedScalar', 'SingleJetpackForwardSpeedScalar', 'BonusHoverboardForwardSpeedScalar')

# 创造模式总开关涉及的标志位
CREATIVE_FLAGS = ('bCreativeModeActive', 'bCreativeAllCatalogItemsUnlocked', 'bCreativeFreeOxygenOn',
                  'bCreativeFreeFuelOn', 'bCreativeInvisibleToHazardsOn', 'bCreativeInvincibleOn',
                  'bCreativeUnlimitedBackpackPowerOn')


def _code_write(ue, addr, data):
    h = ue.t.h
    old = w.DWORD()
    if not k32.VirtualProtectEx(h, ctypes.c_void_p(addr), len(data), 0x40, ctypes.byref(old)):
        return False
    ok = ue.t.write(addr, data)
    k32.VirtualProtectEx(h, ctypes.c_void_p(addr), len(data), old.value, ctypes.byref(old))
    return ok


def _wf32(ue, obj, name, val):
    p = ue.prop(obj, name)
    if not p:
        return False
    return ue.wf32(obj + p['offset'], val)


def _topup_item(ue, ic, force_full):
    """把 ItemComponent 的 Amount 填满（容量 0<cap<=256 才算资源格）。返回是否写入。"""
    cap = ue.f32p(ic, 'Capacity', 0.0)
    if cap <= 0.0 or cap > 256.0:
        return 0
    max_amount = int(round(cap * FULL_UNIT))
    cur = ue.i32p(ic, 'Amount', 0)
    if (force_full and cur < max_amount) or (0 < cur < max_amount):
        ue.wi32p(ic, 'Amount', max_amount)
        return 1
    return 0


def _free_power(ue, comp, enable):
    """和 astro_cheats.free_power 相同：Enabled 字节 bit 0x80 = bFreePower。"""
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


class WorldScan:
    """后台异步扫描 GObjects 缓存（打印机 / 燃料组件 / 喷气背包 / 资源格 / 滑板电源 / 太阳）。
    扫描放在独立线程里跑，绝不阻塞每 tick 的作弊主循环（性能优化）。"""

    def __init__(self):
        self.lock = threading.Lock()
        self.scanning = False
        self.last = 0.0
        self.req_key = None
        self.world = 0
        # 扫描结果
        self.printers = []
        self.fuel_consumers = []
        self.jetpacks = []
        self.item_comps = []
        self.fuel_items = []
        self.hover_power = []
        self.sun = 0
        # v2.3 新增扫描结果
        self.converters = []        # ActorItemConverterComponent（熔炉/化学实验室）
        self.research_comps = []    # ActorResearchComponent（研究仓）
        self.solar_gens = []        # ActorSolarPowerGeneratorComponent（太阳能板）
        self.wind_gens = []         # ActorWindPowerGeneratorComponent（风力机）
        self.atmos = []             # AtmosphericCondenser_C（大气冷凝器）
        self.soil = []              # MineralExtractor_C（土壤离心机）
        self.jet_overrides = []     # JetpackMovementOverrideComponent（喷气背包推力）
        # 原始值（还原用）
        self.printer_saved = {}
        self.machine_saved = {}
        self.atmos_saved = {}
        self.soil_saved = {}
        self.research_saved = {}
        self.solar_saved = {}
        self.wind_saved = {}
        self.jet_saved = {}
        self.creative_saved = None
        self.saved_rates = {}
        self.fuel_patched = None
        self.hard_saved = None
        self.day_saved = None
        self.storm_saved = None
        self.unlock_saved = None
        self.unlock_buf = 0
        self.unlock_gs = 0
        self._h = None
        # v2.4
        self.flight_saved = None
        self.veh_saved = {}

    # ---------- 世界切换 ----------
    def bind_world(self, world):
        """切存档 / 切星球后旧指针作废：清掉世界对象缓存和原始值缓存。"""
        if world and world != self.world:
            old = self.world
            self.world = world
            if old:
                self._reset_world()

    def _reset_world(self):
        self.printers = []
        self.fuel_consumers = []
        self.jetpacks = []
        self.item_comps = []
        self.fuel_items = []
        self.hover_power = []
        self.sun = 0
        self.converters = []
        self.research_comps = []
        self.solar_gens = []
        self.wind_gens = []
        self.atmos = []
        self.soil = []
        self.jet_overrides = []
        self.printer_saved = {}
        self.machine_saved = {}
        self.atmos_saved = {}
        self.soil_saved = {}
        self.research_saved = {}
        self.solar_saved = {}
        self.wind_saved = {}
        self.jet_saved = {}
        self.creative_saved = None
        self.saved_rates = {}
        self.fuel_patched = None
        self.hard_saved = None
        self.day_saved = None
        self.storm_saved = None
        self.unlock_saved = None
        self.unlock_gs = 0
        self.flight_saved = None
        self.veh_saved = {}
        if self.unlock_buf and self._h:
            try:
                k32.VirtualFreeEx(self._h, ctypes.c_void_p(self.unlock_buf), 0, 0x8000)
            except Exception:
                pass
        self.unlock_buf = 0
        self.last = 0.0
        self.req_key = None

    def clear(self):
        """断开游戏时调用"""
        self.world = 0
        self._reset_world()
        self.scanning = False

    # ---------- 异步扫描 ----------
    def request(self, ue, classes, interval=20.0, force=False):
        want = set(classes)
        if 'SolarSystem' in want and self.sun:
            want.discard('SolarSystem')      # 太阳指针已找到就不用再扫
        if not want:
            return
        key = tuple(sorted(want))
        now = time.time()
        with self.lock:
            if self.scanning:
                return
            if not force and key == self.req_key and now - self.last < interval:
                return
            self.scanning = True
            self.req_key = key
        threading.Thread(target=self._scan_thread, args=(ue, list(key)), daemon=True).start()

    def _scan_thread(self, ue, classes):
        try:
            res = sp.scan_instances(ue, list(classes))
            # 同名 UClass 有多个的蓝图类（大气冷凝器 / 土壤离心机）改用按类名扫描，避免漏掉
            bn = [c for c in classes if c in ('AtmosphericCondenser_C', 'MineralExtractor_C')]
            if bn:
                try:
                    r2 = sp.scan_instances_by_name(ue, bn)
                    for k in bn:
                        if r2.get(k) and not res.get(k):
                            res[k] = r2[k]
                except Exception:
                    pass
            out = {}
            if 'PrinterComponent' in classes:
                out['printers'] = res.get('PrinterComponent', [])
            if 'FuelConsumerComponent' in classes:
                out['fuel_consumers'] = res.get('FuelConsumerComponent', [])
            if 'HydrazineJetpack_BP_C' in classes:
                out['jetpacks'] = res.get('HydrazineJetpack_BP_C', [])
            if 'ItemComponent' in classes:
                ics = res.get('ItemComponent', [])
                fuel = []
                for ic in ics:
                    try:
                        it = ue.read_obj(ic, 'ItemType')
                        st = ue.read_obj(ic, 'storedSubItemType')
                        tn = ue.obj_name(it).lower() if it else ''
                        sn = ue.obj_name(st).lower() if st else ''
                        if 'hydrazine' in tn or tn == 'fuel_c' or 'hydrazine' in sn or sn == 'fuel_c':
                            fuel.append(ic)
                    except Exception:
                        pass
                out['item_comps'] = ics
                out['fuel_items'] = fuel
            if 'PowerComponent' in classes:
                hover = []
                for pc in res.get('PowerComponent', []):
                    try:
                        o = ue.u64(pc + 0x20)
                        if not o:
                            continue
                        onm = ue.obj_name(o)
                        if onm.startswith('Default__'):
                            continue
                        if 'Hoverboard' in onm or 'Hoverboard' in ue.class_name(o):
                            hover.append(pc)
                    except Exception:
                        pass
                out['hover_power'] = hover
            if 'SolarSystem' in classes:
                ss = res.get('SolarSystem', [])
                if ss:
                    sun = ue.read_obj(ss[0], 'Sun')
                    if sun:
                        out['sun'] = sun
            # ---- v2.3 新类别 ----
            if 'ActorItemConverterComponent' in classes:
                out['converters'] = res.get('ActorItemConverterComponent', [])
            if 'ActorResearchComponent' in classes:
                out['research_comps'] = res.get('ActorResearchComponent', [])
            if 'ActorSolarPowerGeneratorComponent' in classes:
                out['solar_gens'] = res.get('ActorSolarPowerGeneratorComponent', [])
            if 'ActorWindPowerGeneratorComponent' in classes:
                out['wind_gens'] = res.get('ActorWindPowerGeneratorComponent', [])
            if 'JetpackMovementOverrideComponent' in classes:
                out['jet_overrides'] = res.get('JetpackMovementOverrideComponent', [])
            if 'AtmosphericCondenser_C' in classes:
                out['atmos'] = res.get('AtmosphericCondenser_C', [])
            if 'MineralExtractor_C' in classes:
                out['soil'] = res.get('MineralExtractor_C', [])
            for k, v in out.items():
                setattr(self, k, v)
            self.last = time.time()
        except Exception:
            pass
        finally:
            with self.lock:
                self.scanning = False


# ------------------------------------------------------------------ 代码补丁：IsFuelFreeCreative
def _patch_fuel_free(ue, ws, on):
    addr = ue.base + RVA_FUEL_FREE
    if on:
        if ws.fuel_patched is not None:
            return
        cur = ue.t.read(addr, 4)
        if not cur or len(cur) < 4:
            return
        if cur[:3] == b'\xb0\x01\xc3':
            ws.fuel_patched = b''
        elif cur[:2] == b'\xf6\x81':
            # 只有确认原函数是 F6 81 ...（test 指令开头）才打补丁，版本不符就不动代码，避免弄崩游戏
            ws.fuel_patched = cur[:3]
            _code_write(ue, addr, b'\xb0\x01\xc3')   # mov al, 1; ret
        else:
            ws.fuel_patched = None
    else:
        if ws.fuel_patched is None:
            return
        if ws.fuel_patched:
            _code_write(ue, addr, ws.fuel_patched)
        ws.fuel_patched = None


# ------------------------------------------------------------------ 解锁全部图纸
def unlock_all(ue, g, ws):
    gs = g.gs
    if not gs:
        return False
    p = ue.prop(gs, 'UnlockedItemTypes')
    pk = ue.prop(gs, 'KnownItemTypes')
    if not p or not pk:
        return False
    ua = gs + p['offset']
    ka = gs + pk['offset']
    ud = ue.u64(ua)
    uc = ue.i32(ua + 8)
    um = ue.i32(ua + 12)
    kd = ue.u64(ka)
    kc = ue.i32(ka + 8)
    if not kd or kc <= 0 or kc > 5000:
        return False
    if ws.unlock_saved is None or ws.unlock_gs != gs:
        # 第一次（或切了存档）：记住原始数组
        ws.unlock_saved = (ud, uc, um)
        ws.unlock_gs = gs
        ws._h = ue.t.h
        if ws.unlock_buf:
            k32.VirtualFreeEx(ue.t.h, ctypes.c_void_p(ws.unlock_buf), 0, 0x8000)
            ws.unlock_buf = 0
    if uc == kc and ws.unlock_buf and ud == ws.unlock_buf:
        return True   # 已经改好了
    kraw = ue.t.read(kd, kc * 8)
    if not kraw:
        return False
    buf = k32.VirtualAllocEx(ue.t.h, None, kc * 8 + 16, 0x3000, 0x04)
    if not buf:
        return False
    if not ue.t.write(buf, kraw) or not ue.t.write(ua, struct.pack('<Qii', buf, kc, kc)):
        k32.VirtualFreeEx(ue.t.h, ctypes.c_void_p(buf), 0, 0x8000)
        return False
    if ws.unlock_buf:
        k32.VirtualFreeEx(ue.t.h, ctypes.c_void_p(ws.unlock_buf), 0, 0x8000)
    ws.unlock_buf = buf
    return True


def restore_unlock(ue, g, ws):
    try:
        if ws.unlock_saved and g.gs and ws.unlock_gs == g.gs:
            p = ue.prop(g.gs, 'UnlockedItemTypes')
            if p:
                ud, uc, um = ws.unlock_saved
                ue.t.write(g.gs + p['offset'], struct.pack('<Qii', ud, uc, um))
    finally:
        if ws.unlock_buf and ws._h:
            try:
                k32.VirtualFreeEx(ws._h, ctypes.c_void_p(ws.unlock_buf), 0, 0x8000)
            except Exception:
                pass
        ws.unlock_buf = 0
        ws.unlock_saved = None
        ws.unlock_gs = 0


# ------------------------------------------------------------------ 应用 / 还原
def apply_extra(ue, g, opt, ws):
    p = g.pawn
    if not p or not g.ok or ws is None:
        return
    ws.bind_world(g.world)

    # 需要哪些 GObjects 扫描 → 丢给后台线程（不阻塞）
    need = []
    if opt.get('worldprint'):
        need.append('PrinterComponent')
    if opt.get('jetpack'):
        need += ['FuelConsumerComponent', 'HydrazineJetpack_BP_C', 'ItemComponent']
    if opt.get('day'):
        need.append('SolarSystem')
    if opt.get('power'):
        need.append('PowerComponent')
    # v2.3
    if opt.get('machine'):
        need += ['ActorItemConverterComponent', 'AtmosphericCondenser_C', 'MineralExtractor_C']
    if opt.get('machine') or opt.get('research_rate'):
        need.append('ActorResearchComponent')
    if opt.get('solar_mult'):
        need.append('ActorSolarPowerGeneratorComponent')
    if opt.get('wind_max'):
        need.append('ActorWindPowerGeneratorComponent')
    if opt.get('jet_thrust'):
        need.append('JetpackMovementOverrideComponent')
    if need:
        ws.request(ue, need)

    # 1) 氧气消耗倍率
    if opt.get('oxygenuse') and not opt.get('oxygen'):
        v = max(0.01, min(2.0, float(opt['oxygenuse'])))
        ue.wf32p(p, 'OxygenUseMultiplier', v)

    # 2) 无视地形硬度
    if opt.get('hardness') and g.deform:
        fp = ue.field_ptr(g.deform, 'RepAugmentState', 'AugmentedHardnessTier')
        if fp is not None:
            if ws.hard_saved is None:
                cur = ue.f32(fp)
                ws.hard_saved = cur if 0.0 <= cur < 9.5 else 0.0
            ue.wf32(fp, 10.0)
        elif ws.hard_saved is None:
            ws.hard_saved = 0.0
        ue.write_boolp(g.deform, 'bCreativeModeIgnoreHardness', True)
        ue.wf32p(g.deform, 'DeformTier', 3.0)

    # 3) 全部打印机免费 + 秒造
    if opt.get('worldprint'):
        for pr in ws.printers:
            if not pr:
                continue
            if pr not in ws.printer_saved:
                ws.printer_saved[pr] = (ue.read_boolp(pr, 'RequireResources'),
                                        ue.read_boolp(pr, 'RequiresPower'),
                                        ue.f32p(pr, 'PrintSpeed', 0.25))
            ue.write_boolp(pr, 'RequireResources', False)
            ue.write_boolp(pr, 'RequiresPower', False)
            ue.wf32p(pr, 'PrintSpeed', 5.0)

    # 4) 无限喷气背包 / 推进器 / 载具燃料
    if opt.get('jetpack'):
        _patch_fuel_free(ue, ws, True)
        for fc in ws.fuel_consumers:
            if not fc:
                continue
            if fc not in ws.saved_rates:
                rate = ue.f32p(fc, 'ConsumptionRate', 0.0075)
                ws.saved_rates[fc] = rate if 0.00001 < rate < 100 else None
            _wf32(ue, fc, 'ConsumptionRate', 0.0)
        for jet in ws.jetpacks:
            if not jet:
                continue
            try:
                if ue.read_obj(jet, 'AstroCharacter') != p:
                    continue
            except Exception:
                continue
            rf = ue.prop(jet, 'RemainingFuelStateReplicated')
            if rf:
                ue.t.write(jet + rf['offset'], b'\x00\x00')
            ic = ue.read_obj(jet, 'ItemComponent')
            if ic:
                _topup_item(ue, ic, True)
        for ic in ws.fuel_items:
            _topup_item(ue, ic, False)

    # 5) 永久白天（锁太阳）
    # 实测结论：FreezeOrbit=True 时 LastCalculatedNormalizedDayTime 不再重算，写 DayTimeBias 无效；
    # 解冻后 DayTimeBias 生效（daytime = 原时间 + bias）。所以夜晚时先解冻 ~0.75 秒，
    # 用 bias 把时间拨到正午 (0.5)，再重新冻结。
    if opt.get('day') and ws.sun:
        sun = ws.sun
        try:
            sd = ws.day_saved
            if sd is None:
                sd = {'bias': ue.f32p(sun, 'DayTimeBias', 0.0),
                      'freeze': ue.read_boolp(sun, 'FreezeOrbit') or False,
                      'bias_new': None, 'move_until': 0.0, 'frozen': False}
                ws.day_saved = sd
            now = time.time()
            d = ue.f32p(sun, 'LastCalculatedNormalizedDayTime', 0.5)
            night = (d < 0.27 or d > 0.73)
            if night and sd['bias_new'] is None:
                # 现在是夜晚：解冻并把时间拨到正午
                sd['bias_new'] = sd['bias'] + (0.5 - d)
                sd['move_until'] = now + 0.75
                ue.wf32p(sun, 'DayTimeBias', sd['bias_new'])
                ue.write_boolp(sun, 'FreezeOrbit', False)
                sd['frozen'] = False
            elif sd['bias_new'] is not None and now < sd['move_until']:
                # 拨动中：保持解冻，并重写一次 bias
                ue.wf32p(sun, 'DayTimeBias', sd['bias_new'])
                ue.write_boolp(sun, 'FreezeOrbit', False)
                sd['frozen'] = False
            else:
                sd['bias_new'] = None
                ue.write_boolp(sun, 'FreezeOrbit', True)
                sd['frozen'] = True
        except Exception:
            pass

    # 6) 关闭风暴
    if opt.get('storm') and g.gs:
        if ws.storm_saved is None:
            ws.storm_saved = ue.read_boolp(g.gs, 'StormsEnabled')
        ue.write_boolp(g.gs, 'StormsEnabled', False)

    # 7) 解锁全部图纸
    if opt.get('unlock') and g.gs:
        try:
            unlock_all(ue, g, ws)
        except Exception:
            pass

    # 8) 无限能量扩展：滑板等 Hoverboard 的电源
    if opt.get('power'):
        for pc in ws.hover_power:
            try:
                _free_power(ue, pc, True)
            except Exception:
                pass

    # 9) 生产机器免电 + 秒完成（熔炉 / 化学实验室 / 大气冷凝器 / 土壤离心机）
    if opt.get('machine'):
        for cv in ws.converters:
            try:
                if not cv:
                    continue
                if cv not in ws.machine_saved:
                    ws.machine_saved[cv] = (ue.read_boolp(cv, 'bIgnoresPower'),
                                            ue.f32p(cv, 'MinPowerUnitProductionTime', 60.0),
                                            ue.f32p(cv, 'MaxPowerUnitProductionTime', 15.0))
                ue.write_boolp(cv, 'bIgnoresPower', True)
                ue.wf32p(cv, 'MinPowerUnitProductionTime', 0.02)
                ue.wf32p(cv, 'MaxPowerUnitProductionTime', 0.02)
            except Exception:
                pass
        for a in ws.atmos:
            try:
                if not a:
                    continue
                if a not in ws.atmos_saved:
                    ws.atmos_saved[a] = ue.f32p(a, 'BaseProductionRate', 0.1)
                base = ws.atmos_saved[a]
                ue.wf32p(a, 'BaseProductionRate', max(base, 0.001) * 500.0)
            except Exception:
                pass
        for a in ws.soil:
            try:
                if not a:
                    continue
                if a not in ws.soil_saved:
                    ws.soil_saved[a] = (ue.f32p(a, 'TankUnitConsumeDuration', 2.0),
                                        ue.f32p(a, 'SpinStartDuration', 2.0),
                                        ue.f32p(a, 'SpinStopDuration', 2.5),
                                        ue.f32p(a, 'SpinnerSpinDuration', 0.5))
                ue.wf32p(a, 'TankUnitConsumeDuration', 0.02)
                ue.wf32p(a, 'SpinStartDuration', 0.02)
                ue.wf32p(a, 'SpinStopDuration', 0.02)
                ue.wf32p(a, 'SpinnerSpinDuration', 0.02)
            except Exception:
                pass

    # 10) 研究仓速度（研究提速倍率；开了“机器秒完成”时额外 ×50 近乎秒出）
    if opt.get('research_rate') or opt.get('machine'):
        rr = 0.0
        if opt.get('research_rate'):
            try:
                rr = max(rr, max(1.0, min(20.0, float(opt['research_rate']))))
            except Exception:
                pass
        if opt.get('machine'):
            rr = max(rr, 50.0)
        if rr > 0:
            for rc in ws.research_comps:
                try:
                    if not rc:
                        continue
                    if rc not in ws.research_saved:
                        ws.research_saved[rc] = (ue.f32p(rc, 'MinimumResearchRateMultiplier', 0.01),
                                                 ue.f32p(rc, 'MaximumResearchRateMutliplier', 2.0))
                    mn, mx = ws.research_saved[rc]
                    ue.wf32p(rc, 'MinimumResearchRateMultiplier', max(mn, 0.01) * rr)
                    ue.wf32p(rc, 'MaximumResearchRateMutliplier', max(mx, 1.0) * rr)
                except Exception:
                    pass

    # 11) 太阳能强度倍率（太阳能板输出 ×倍率）
    if opt.get('solar_mult'):
        try:
            mult = max(1.0, min(20.0, float(opt['solar_mult'])))
        except Exception:
            mult = 1.0
        for gen in ws.solar_gens:
            try:
                if not gen:
                    continue
                if gen not in ws.solar_saved:
                    mn = ue.f32p(gen, 'MinPowerOutput', 1.0)
                    mx = ue.f32p(gen, 'MaxPowerOutput', 1.0)
                    ws.solar_saved[gen] = (mn if mn > 0 else 1.0, mx if mx > 0 else 1.0)
                mn, mx = ws.solar_saved[gen]
                ue.wf32p(gen, 'MinPowerOutput', mn * mult)
                ue.wf32p(gen, 'MaxPowerOutput', mx * mult)
            except Exception:
                pass

    # 12) 风力强制最大（风力机输出固定为 ×20 满功率）
    if opt.get('wind_max'):
        for gen in ws.wind_gens:
            try:
                if not gen:
                    continue
                if gen not in ws.wind_saved:
                    mn = ue.f32p(gen, 'MinPowerOutput', 1.0)
                    mx = ue.f32p(gen, 'MaxPowerOutput', 1.0)
                    ws.wind_saved[gen] = (mn if mn > 0 else 1.0, mx if mx > 0 else 1.0)
                mn, mx = ws.wind_saved[gen]
                ue.wf32p(gen, 'MinPowerOutput', mn * 20.0)
                ue.wf32p(gen, 'MaxPowerOutput', mx * 20.0)
            except Exception:
                pass

    # 13) 喷气背包推力倍率
    if opt.get('jet_thrust'):
        try:
            mult = max(1.0, min(20.0, float(opt['jet_thrust'])))
        except Exception:
            mult = 1.0
        for ov in ws.jet_overrides:
            try:
                if not ov:
                    continue
                if ov not in ws.jet_saved:
                    ws.jet_saved[ov] = {nm: ue.f32p(ov, nm, 0.0) for nm in JET_FIELDS}
                for nm in JET_FIELDS:
                    base = ws.jet_saved[ov].get(nm) or 0.0
                    if base > 0.0:
                        ue.wf32p(ov, nm, base * mult)
            except Exception:
                pass

    # 14) 创造模式总开关
    if opt.get('creative_all') and g.gs:
        try:
            if ws.creative_saved is None:
                ws.creative_saved = {nm: ue.read_boolp(g.gs, nm) for nm in CREATIVE_FLAGS}
            for nm in CREATIVE_FLAGS:
                ue.write_boolp(g.gs, nm, True)
        except Exception:
            pass

    # 15) 自由飞行（v2.5 修正：重力只降到 2.0，绝不归零 —— 归零会让游戏的重力“上方向”失效、镜头歪 90°）
    #     悬停 / 升降由 GUI 的 _flight_step 每 ~0.06s 把 z 锁在 fly_z 并清零 Velocity.z 实现
    if opt.get('flight') and g.mc:
        try:
            if ws.flight_saved is None:
                cur = ue.f32p(g.mc, 'Gravity', 10.0)
                ws.flight_saved = cur if cur > 0.0 else 10.0
            ue.wf32p(g.mc, 'Gravity', min(2.0, ws.flight_saved))
        except Exception:
            pass

    # 16) 载具速度倍率（所有载具的 PhysicsMovementComponent.MaxSpeed ×倍率）
    if opt.get('veh_speed'):
        try:
            mult = max(1.0, min(20.0, float(opt['veh_speed'])))
        except Exception:
            mult = 1.0
        try:
            for a in iter_actors(ue, g):
                if not a:
                    continue
                if ue.class_name(a) not in VEHICLE_SPEED_CLASSES:
                    continue
                pm = ue.read_obj(a, 'PhysicsMovement')
                if not pm:
                    continue
                if pm not in ws.veh_saved:
                    base = ue.f32p(pm, 'MaxSpeed', 0.0)
                    if base <= 0.0:
                        continue
                    ws.veh_saved[pm] = base
                ue.wf32p(pm, 'MaxSpeed', ws.veh_saved[pm] * mult)
        except Exception:
            pass


def restore_extra(ue, g, opt, ws):
    p = g.pawn
    if not p or not g.ok or ws is None:
        return
    try:
        if opt.get('oxygenuse'):
            ue.wf32p(p, 'OxygenUseMultiplier', 1.0)
        if opt.get('hardness') and g.deform:
            fp = ue.field_ptr(g.deform, 'RepAugmentState', 'AugmentedHardnessTier')
            if fp is not None and ws.hard_saved is not None:
                ue.wf32(fp, ws.hard_saved)
            ue.write_boolp(g.deform, 'bCreativeModeIgnoreHardness', False)
            ue.wf32p(g.deform, 'DeformTier', 0.0)
            ws.hard_saved = None
        if opt.get('worldprint'):
            for pr, orig in list(ws.printer_saved.items()):
                if not pr:
                    continue
                rr, rp, spd = orig
                if rr is not None:
                    ue.write_boolp(pr, 'RequireResources', rr)
                if rp is not None:
                    ue.write_boolp(pr, 'RequiresPower', rp)
                ue.wf32p(pr, 'PrintSpeed', spd if spd and spd > 0 else 0.25)
            ws.printer_saved = {}
        if opt.get('jetpack'):
            _patch_fuel_free(ue, ws, False)
            for fc, r in list(ws.saved_rates.items()):
                if r is not None:
                    _wf32(ue, fc, 'ConsumptionRate', r)
            ws.saved_rates = {}
        if opt.get('day') and ws.sun and ws.day_saved:
            s = ws.day_saved
            try:
                # 还原成原本的 DayTimeBias 和 FreezeOrbit（时间回到自然昼夜循环）
                ue.wf32p(ws.sun, 'DayTimeBias', s['bias'])
                ue.write_boolp(ws.sun, 'FreezeOrbit', s['freeze'])
            except Exception:
                pass
            ws.day_saved = None
        if opt.get('storm') and g.gs:
            if ws.storm_saved is not None:
                ue.write_boolp(g.gs, 'StormsEnabled', ws.storm_saved)
            else:
                ue.write_boolp(g.gs, 'StormsEnabled', True)
            ws.storm_saved = None
        if opt.get('unlock'):
            restore_unlock(ue, g, ws)
        if opt.get('power'):
            for pc in ws.hover_power:
                try:
                    _free_power(ue, pc, False)
                except Exception:
                    pass
        # ---------- v2.3 还原 ----------
        if opt.get('machine'):
            for cv, orig in list(ws.machine_saved.items()):
                try:
                    ig, mn, mx = orig
                    if ig is not None:
                        ue.write_boolp(cv, 'bIgnoresPower', ig)
                    ue.wf32p(cv, 'MinPowerUnitProductionTime', mn)
                    ue.wf32p(cv, 'MaxPowerUnitProductionTime', mx)
                except Exception:
                    pass
            ws.machine_saved = {}
            for a, base in list(ws.atmos_saved.items()):
                try:
                    ue.wf32p(a, 'BaseProductionRate', base)
                except Exception:
                    pass
            ws.atmos_saved = {}
            for a, orig in list(ws.soil_saved.items()):
                try:
                    t, s1, s2, s3 = orig
                    ue.wf32p(a, 'TankUnitConsumeDuration', t)
                    ue.wf32p(a, 'SpinStartDuration', s1)
                    ue.wf32p(a, 'SpinStopDuration', s2)
                    ue.wf32p(a, 'SpinnerSpinDuration', s3)
                except Exception:
                    pass
            ws.soil_saved = {}
        if opt.get('research_rate') or opt.get('machine'):
            for rc, orig in list(ws.research_saved.items()):
                try:
                    ue.wf32p(rc, 'MinimumResearchRateMultiplier', orig[0])
                    ue.wf32p(rc, 'MaximumResearchRateMutliplier', orig[1])
                except Exception:
                    pass
            ws.research_saved = {}
        if opt.get('solar_mult'):
            for gen, orig in list(ws.solar_saved.items()):
                try:
                    ue.wf32p(gen, 'MinPowerOutput', orig[0])
                    ue.wf32p(gen, 'MaxPowerOutput', orig[1])
                except Exception:
                    pass
            ws.solar_saved = {}
        if opt.get('wind_max'):
            for gen, orig in list(ws.wind_saved.items()):
                try:
                    ue.wf32p(gen, 'MinPowerOutput', orig[0])
                    ue.wf32p(gen, 'MaxPowerOutput', orig[1])
                except Exception:
                    pass
            ws.wind_saved = {}
        if opt.get('jet_thrust'):
            for ov, d in list(ws.jet_saved.items()):
                for nm, base in d.items():
                    try:
                        ue.wf32p(ov, nm, base)
                    except Exception:
                        pass
            ws.jet_saved = {}
        if opt.get('creative_all') and ws.creative_saved is not None:
            for nm, v in ws.creative_saved.items():
                try:
                    if v is not None and g.gs:
                        ue.write_boolp(g.gs, nm, v)
                except Exception:
                    pass
            ws.creative_saved = None
        if opt.get('flight'):
            if ws.flight_saved is not None and g.mc:
                try:
                    # 如果这次同时关闭了「低重力」滑块，ac.restore 已把 Gravity 还原成默认值，别再覆盖回去
                    if not opt.get('gravity'):
                        ue.wf32p(g.mc, 'Gravity', ws.flight_saved)
                except Exception:
                    pass
            ws.flight_saved = None
        if opt.get('veh_speed'):
            for pm, base in list(ws.veh_saved.items()):
                try:
                    ue.wf32p(pm, 'MaxSpeed', base)
                except Exception:
                    pass
            ws.veh_saved = {}
    except Exception:
        pass


def topup_all_items(ue, ws):
    """一键补满：扫描所有 ItemComponent，把有资源的格子 Amount 填到满。返回补满数量。"""
    res = sp.scan_instances(ue, ['ItemComponent']).get('ItemComponent', [])
    ws.item_comps = res
    n = 0
    for ic in res:
        try:
            n += _topup_item(ue, ic, False)
        except Exception:
            pass
    return n


# ------------------------------------------------------------------ 传送（坐标读写）
def get_pos(ue, g):
    root = ue.read_obj(g.pawn, 'RootComponent')
    if not root:
        return None
    raw = ue.t.read(root + C2W_TRANS, 12)
    if not raw:
        return None
    x, y, z = struct.unpack('<3f', raw)
    if not (-1e8 < x < 1e8 and -1e8 < y < 1e8 and -1e8 < z < 1e8):
        return None
    return (x, y, z)


def is_free(ue, g):
    """角色是否处于自由状态（没有坐在座椅 / 载具上）。坐在座位时 RootComponent 被挂到父组件上，
    位置由父级相对变换决定，直接写坐标会错位，所以传送类操作必须先检查这个。"""
    root = ue.read_obj(g.pawn, 'RootComponent')
    if not root:
        return False
    p = ue.prop(root, 'AttachParent')
    if not p:
        return True
    return ue.u64(root + p['offset']) == 0


def set_pos(ue, g, pos):
    root = ue.read_obj(g.pawn, 'RootComponent')
    if not root:
        return False
    ap = ue.prop(root, 'AttachParent')
    if ap and ue.u64(root + ap['offset']):
        return False          # 坐在座椅/载具里：拒绝写入，避免把相对坐标写坏
    x, y, z = pos
    data = struct.pack('<3f', float(x), float(y), float(z))
    ok = ue.t.write(root + C2W_TRANS, data)
    p = ue.prop(root, 'RelativeLocation')
    if p:
        ok = ue.t.write(root + p['offset'], data) or ok
    return ok


def fly_up(ue, g, dz=3000.0):
    pos = get_pos(ue, g)
    if not pos:
        return False
    return set_pos(ue, g, (pos[0], pos[1], pos[2] + dz))


# ------------------------------------------------------------------ v2.4 新增：场景扫描 / 回基地 / 吸资源 / 土壤
def iter_actors(ue, g):
    """返回 PersistentLevel 里所有 Actor 指针列表"""
    try:
        pl = ue.read_obj(g.world, 'PersistentLevel')
        if not pl:
            return []
        ad = ue.u64(pl + 0x98)
        cnt = ue.i32(pl + 0xA0)
        if not ad or cnt <= 0 or cnt > 200000:
            return []
        raw = ue.t.read(ad, cnt * 8)
        if not raw:
            return []
        return [a for a in struct.unpack('<%dQ' % cnt, raw) if a]
    except Exception:
        return []


def actor_pos(ue, a):
    """读 Actor 的 RootComponent 世界坐标（全零视为未加载/占位）"""
    try:
        r = ue.read_obj(a, 'RootComponent')
        if not r:
            return None
        raw = ue.t.read(r + C2W_TRANS, 12)
        if not raw:
            return None
        x, y, z = struct.unpack('<3f', raw)
        if abs(x) < 1.0 and abs(y) < 1.0 and abs(z) < 1.0:
            return None
        if not (-1e8 < x < 1e8 and -1e8 < y < 1e8 and -1e8 < z < 1e8):
            return None
        return (x, y, z)
    except Exception:
        return None


def find_nearest_shelter(ue, g):
    """在已加载的场景里找离玩家最近的庇护所（Shelter_*）。返回 (pos, classname) 或 None"""
    ppos = get_pos(ue, g)
    best = None
    for a in iter_actors(ue, g):
        try:
            cn = ue.class_name(a)
        except Exception:
            continue
        if not cn.startswith('Shelter'):
            continue
        if any(x in cn for x in ('Slot', 'Rig', 'Body', 'Door', 'Light')):
            continue
        p = actor_pos(ue, a)
        if not p:
            continue
        d = 0.0 if ppos is None else ((p[0] - ppos[0]) ** 2 + (p[1] - ppos[1]) ** 2 + (p[2] - ppos[2]) ** 2) ** 0.5
        if best is None or d < best[2]:
            best = (p, cn, d)
    if best is None:
        return None
    return best[0], best[1]


def _move_actor_to(ue, a, x, y, z):
    try:
        r = ue.read_obj(a, 'RootComponent')
        if not r:
            return False
        data = struct.pack('<3f', float(x), float(y), float(z))
        ok = ue.t.write(r + C2W_TRANS, data)
        p = ue.prop(r, 'RelativeLocation')
        if p:
            ok = ue.t.write(r + p['offset'], data) or ok
        return ok
    except Exception:
        return False


def _player_basis(ue, g):
    """读角色的 (pos, forward, right, up)（世界坐标系，cm）"""
    pawn = g.pawn
    root = ue.read_obj(pawn, 'RootComponent')
    if not root:
        return None
    raw = ue.t.read(root + 0x1D0, 0x28)      # C2W: quat(16) + trans(12) + scale(12)
    if not raw or len(raw) < 0x28:
        return None
    qx, qy, qz, qw = struct.unpack_from('<4f', raw, 0)
    px, py, pz = struct.unpack_from('<3f', raw, 0x10)
    if abs(qx) + abs(qy) + abs(qz) + abs(qw) < 0.5:
        return (px, py, pz), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
    fwd = (1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy + qw * qz), 2 * (qx * qz - qw * qy))
    right = (2 * (qx * qy - qw * qz), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz + qw * qx))
    up = (2 * (qx * qz + qw * qy), 2 * (qy * qz - qw * qx), 1 - 2 * (qx * qx + qy * qy))
    return (px, py, pz), fwd, right, up


def read_cam_axes(ue, g):
    """读相机 POV，返回 (forward, right, up) 三个单位向量（世界坐标，cm）。失败返回 None。"""
    try:
        cam_mgr = ue.read_obj(g.pc, 'PlayerCameraManager')
        if not cam_mgr:
            return None
        cp = ue.prop(cam_mgr, 'CameraCachePrivate') or ue.prop(cam_mgr, 'CameraCache')
        if not cp:
            return None
        raw = ue.t.read(cam_mgr + cp['offset'] + 0x10, 28)
        if not raw:
            return None
        cam = struct.unpack('<7f', raw)
        if not (-1e7 < cam[0] < 1e7):
            return None
        pr = math.radians(cam[3])
        yr = math.radians(cam[4])
        rr = math.radians(cam[5])
        sp_, cp_ = math.sin(pr), math.cos(pr)
        sy_, cy_ = math.sin(yr), math.cos(yr)
        sr, cr = math.sin(rr), math.cos(rr)
        fwd = (cp_ * cy_, cp_ * sy_, sp_)
        right = (sr * sp_ * cy_ - cr * sy_, sr * sp_ * sy_ + cr * cy_, -sr * cp_)
        up = (-(cr * sp_ * cy_ + sr * sy_), cy_ * sr - cr * sp_ * sy_, cr * cp_)
        return fwd, right, up
    except Exception:
        return None


def gravity_up(ue, g):
    """当前重力反方向 = 角色的「上」方向（单位向量）。读不到时按 (0,0,1)。"""
    try:
        if g.mc:
            p = ue.prop(g.mc, 'CurrentGravity')
            if p:
                raw = ue.t.read(g.mc + p['offset'], 12)
                if raw:
                    gx, gy, gz = struct.unpack('<3f', raw)
                    L = (gx * gx + gy * gy + gz * gz) ** 0.5
                    if L > 1e-3:
                        return (-gx / L, -gy / L, -gz / L)
    except Exception:
        pass
    return (0.0, 0.0, 1.0)


def set_fall_guard(ue, g, on):
    """临时无摔伤（关飞行/回基地落地保护用）。on=False 时还原成默认值。"""
    if not g.mc:
        return False
    try:
        if on:
            ue.wf32p(g.mc, 'MinFallingDamageVelocity', 999999.0)
            ue.wf32p(g.mc, 'MaxFallingDamageVelocity', 2000000.0)
        else:
            ue.wf32p(g.mc, 'MinFallingDamageVelocity', 1650.0)
            ue.wf32p(g.mc, 'MaxFallingDamageVelocity', 2950.0)
        return True
    except Exception:
        return False


# 吸取模式：resource = 资源矿 / research = 研究物 / corpse = 尸体·遗失背包 / all = 以上全部
VACUUM_MODES = ('resource', 'research', 'corpse', 'all')


def _vacuum_match(cn, mode):
    if mode == 'research':
        return (cn.startswith('Researchable') or cn.startswith('Research_T2Static')
                or cn.startswith('Research_T1Static'))
    if mode == 'corpse':
        return cn.startswith('Astro_Pack_') or 'AstroCorpse' in cn
    if mode == 'all':
        return _vacuum_match(cn, 'resource') or _vacuum_match(cn, 'research') or _vacuum_match(cn, 'corpse')
    return cn.startswith('ResourceNugget')


def vacuum_resources(ue, g, radius_m=30.0, maxn=40, spawner=None, mode='resource'):
    """把附近（radius_m 米内）散落的资源矿搬到玩家脚前的小网格。返回 (成功数, 失败数)

    v2.5 修复：改用游戏线程里的引擎函数 Actor.K2_SetActorLocation 移动（经 spawner 的 Tick 桩调用），
    引擎会同步组件变换 + 通知渲染 + 处理碰撞，矿会真的出现在脚前并落地。
    v2.6：mode 可选 resource / research / corpse / all（资源矿 / 研究物 / 尸体背包 / 全部）。"""
    if mode not in VACUUM_MODES:
        mode = 'resource'
    ppos = get_pos(ue, g)
    if not ppos:
        return 0, 0
    lim = float(radius_m) * 100.0
    lim2 = lim * lim
    cand = []
    for a in iter_actors(ue, g):
        try:
            cn = ue.class_name(a)
        except Exception:
            continue
        if not _vacuum_match(cn, mode):
            continue
        if cn.startswith(('ResourceNugget', 'Researchable', 'Research_T')) and 'Slot' in cn:
            continue
        try:
            r = ue.read_obj(a, 'RootComponent')
            if not r:
                continue
            ap = ue.prop(r, 'AttachParent')
            if ap and ue.u64(r + ap['offset']) and mode != 'research':
                continue          # 已插在槽位/背包里的跳过（研究物钉在地上，放行）
            raw = ue.t.read(r + C2W_TRANS, 12)
            if not raw:
                continue
            x, y, z = struct.unpack('<3f', raw)
        except Exception:
            continue
        if abs(x) < 1.0 and abs(y) < 1.0 and abs(z) < 1.0:
            continue
        dd = (x - ppos[0]) ** 2 + (y - ppos[1]) ** 2 + (z - ppos[2]) ** 2
        if dd <= lim2:
            cand.append((dd, a))
    cand.sort(key=lambda t: t[0])

    # 以角色朝向为准：排在「正前方」的 5 列网格里
    basis = _player_basis(ue, g)
    if basis:
        p0, fwd, right, up = basis
    else:
        p0, fwd, right, up = ppos, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)

    n = 0
    bad = 0
    # 水平化朝向（去掉沿重力方向的分量）：角色面朝下坡时 fwd 带 -z，直接乘距离会把矿塞进地里
    d_fu = fwd[0] * up[0] + fwd[1] * up[1] + fwd[2] * up[2]
    fx, fy, fz = fwd[0] - up[0] * d_fu, fwd[1] - up[1] * d_fu, fwd[2] - up[2] * d_fu
    fl = (fx * fx + fy * fy + fz * fz) ** 0.5
    if fl > 1e-3:
        fwd = (fx / fl, fy / fl, fz / fl)
    for i, (dd, a) in enumerate(cand[:maxn]):
        col = i % 5
        row = i // 5
        f_dist = 95.0 + row * 48.0
        s_dist = (col - 2.0) * 45.0
        # 胶囊中心在 RootComponent，脚底 ≈ 中心 - 150*up；放在脚前 ~35cm 高处（重力自然落地）
        tx = p0[0] + fwd[0] * f_dist + right[0] * s_dist - up[0] * 115.0
        ty = p0[1] + fwd[1] * f_dist + right[1] * s_dist - up[1] * 115.0
        tz = p0[2] + fwd[2] * f_dist + right[2] * s_dist - up[2] * 115.0
        ok = False
        if spawner is not None and getattr(g, 'pc', 0):
            try:
                ok, _err = spawner.move_actor(g.pc, a, tx, ty, tz)
            except Exception:
                ok = False
        if not ok:
            ok = _move_actor_to(ue, a, tx, ty, tz)   # 兜底（可能只有内存坐标动、画面不动）
        if ok:
            n += 1
        else:
            bad += 1
    return n, bad


def soil_fill(ue, g):
    """土壤罐拉满：把地形工具的 TotalSedimentAvailable 填满。返回 (ok, msg)"""
    d = getattr(g, 'deform', 0)
    if not d:
        return False, t('没找到地形工具（先把地形工具拿在手上）')
    try:
        cap = ue.f32p(d, 'TotalSedimentCapacity', 0.0)
    except Exception as e:
        return False, t('读取土壤字段失败：%s') % e
    try:
        if cap <= 0.0:
            cap = 400.0
            ue.wf32p(d, 'TotalSedimentCapacity', cap)
        ue.wf32p(d, 'TotalSedimentAvailable', cap)
        back = ue.f32p(d, 'TotalSedimentAvailable', 0.0)
        backc = ue.f32p(d, 'TotalSedimentCapacity', 0.0)
    except Exception as e:
        return False, t('写入土壤字段失败：%s') % e
    return True, t('✔ 土壤已拉满（%.0f / %.0f）') % (back, backc)


# ------------------------------------------------------------------ v2.6：任务系统
def missions_status(ue, g):
    """返回 (活跃任务数, 已完成数)；找不到任务管理器返回 None。"""
    try:
        mm = ue.read_obj(g.gs, 'MissionsManager')
        if not mm:
            return None
        pa = ue.prop(mm, 'ActiveMissions')
        pc = ue.prop(mm, 'CompletedMissions')
        if not pa or not pc:
            return None
        return ue.i32(mm + pa['offset'] + 8), ue.i32(mm + pc['offset'] + 8)
    except Exception:
        return None


def missions_active_ids(ue, g, limit=64):
    """列出当前活跃任务的 id 列表（FName 字符串）"""
    try:
        mm = ue.read_obj(g.gs, 'MissionsManager')
        pa = ue.prop(mm, 'ActiveMissions')
        a = mm + pa['offset']
        data = ue.u64(a)
        cnt = ue.i32(a + 8)
        if not data or cnt <= 0 or cnt > limit:
            return []
        out = []
        for i in range(cnt):
            raw = ue.t.read(data + i * 96, 8)
            if not raw or len(raw) < 8:
                break
            out.append(ue.fname(struct.unpack('<I', raw[:4])[0]))
        return out
    except Exception:
        return []


def complete_missions(ue, g, spawner, max_calls=300, time_budget=60.0):
    """v2.6：一键完成当前所有活跃任务。

    原理：AstroMissionsManager 上有引擎自带函数 AuthorityCompleteMission(missionId: FName)，
    经刷物品用的 Tick 桩在游戏线程里 ProcessEvent 调用（和正常完成任务走同一套任务流程：
    发奖励 / 解锁后续任务 / 弹完成提示）。每完成一个，任务列表会变化（该任务进 Completed、
    后续任务激活），所以循环「取当前活跃列表第一个 → 完成 → 等列表变化」直到没有活跃任务。
    返回 (完成数, 说明文字)"""
    mm = ue.read_obj(g.gs, 'MissionsManager')
    if not mm:
        return 0, t('找不到任务管理器（请先进入存档）')
    pa = ue.prop(mm, 'ActiveMissions')
    pc = ue.prop(mm, 'CompletedMissions')
    if not pa or not pc:
        return 0, t('读取任务列表失败（游戏版本可能变了）')
    if spawner is None:
        return 0, t('内部错误：spawner 为空')
    ok, err = spawner.ensure_hooked(g.pc)
    if not ok:
        return 0, t('挂钩失败：%s') % err
    uf = spawner.find_ufunc(mm, 'AuthorityCompleteMission')
    if not uf:
        return 0, t('找不到任务完成函数 AuthorityCompleteMission')
    a = mm + pa['offset']
    c = mm + pc['offset']
    st0 = (ue.i32(a + 8), ue.i32(c + 8))
    t0 = time.time()
    n = 0
    calls = 0
    fails = 0
    while calls < max_calls and (time.time() - t0) < time_budget:
        cnt = ue.i32(a + 8)
        if cnt <= 0:
            break
        data = ue.u64(a)
        if not data:
            break
        raw = ue.t.read(data, 8)
        if not raw or len(raw) < 8:
            break
        pbuf = bytearray(0x10)
        pbuf[0:8] = raw
        calls += 1
        try:
            done = spawner._call(mm, uf, pbuf)
        except Exception:
            done = False
        # 等任务列表变化（最多 1.0 秒）
        changed = False
        t1 = time.time()
        while time.time() - t1 < 1.0:
            time.sleep(0.04)
            cnt2 = ue.i32(a + 8)
            if cnt2 != cnt:
                changed = True
                break
            if cnt2 > 0:
                head = ue.t.read(ue.u64(a), 8)
                if head and head != raw:
                    changed = True
                    break
        if changed:
            n += 1
            fails = 0
        elif not done:
            fails += 1
        else:
            fails += 1
            time.sleep(0.2)
        if fails >= 3:
            break
    st1 = (ue.i32(a + 8), ue.i32(c + 8))
    dt = time.time() - t0
    if n == 0:
        return 0, t('没有可完成的任务（活跃 %d / 已完成 %d）') % st1
    tail = '' if st1[0] == 0 else t('；还剩 %d 个活跃任务（可能没激活完整 / 稍后再点一次）') % st1[0]
    return n, t('✔ 已完成 %d 个任务（活跃 %d→%d，已完成 %d→%d，用时 %.1f 秒）%s') % (
        n, st0[0], st1[0], st0[1], st1[1], dt, tail)


# ------------------------------------------------------------------ v2.6：回基地落点
# 庇护所（Shelter_T4_Starter_C）根节点在地表以下约 5 米，旧版落点 sz+260 会钻进建筑里。
# v2.6：改落在庇护所旁边 (+900, 0) 方向的室外空地（实测：视野开阔、背后无遮挡），
# 先放到地表上方 ~2 米，再靠重力落地（配合落地保护，不掉血；落地后按实测高度记住地表）。
GOHOME_DX = 900.0
GOHOME_DY = 0.0
GOHOME_SURFACE_DZ = 525.0     # 地表相对庇护所根节点的高度（该落点实测）


def gohome_target(shelter_pos, ground_dz=None):
    """回基地的目标落点：庇护所旁边的室外空地，站好时相机不会被建筑挡住。"""
    sx, sy, sz = shelter_pos
    dz = GOHOME_SURFACE_DZ if ground_dz is None else float(ground_dz)
    return (sx + GOHOME_DX, sy + GOHOME_DY, sz + dz + 200.0)


# ------------------------------------------------------------------ v2.6：背包整理 / 清空
def _backpack_parts(ue, g):
    """返回 (slots_comp, [slot_struct_bytes...], [(slot_bytes, item_ptr)...])
    背包 = BackpackRail_C（挂在角色身上 'Backpack Slot' 子 Actor 里），
    'Resource Slots' 数组里每一项都是 FSlotReference（16 字节：SlotsComponent* + slotId），
    直接就是 SlotsComponent.GetSlotItem(Slot) 需要的参数。"""
    pawn = g.pawn
    if not pawn:
        return None, [], []
    try:
        ca = ue.prop(pawn, 'BlueprintCreatedComponents')
        if not ca:
            return None, [], []
        cd = ue.u64(pawn + ca['offset'])
        cc = ue.i32(pawn + ca['offset'] + 8)
        bp = 0
        for i in range(min(cc, 120)):
            o = ue.u64(cd + i * 8)
            if o and ue.obj_name(o) == 'Backpack Slot':
                c = ue.prop(o, 'ChildActor')
                if c:
                    bp = ue.u64(o + c['offset'])
                break
        if not bp:
            return None, [], []
        ps = ue.props(ue.u64(bp + 0x10))
        p_slots = ps.get('Slots')
        p_rs = ps.get('Resource Slots')
        if not p_slots or not p_rs:
            return None, [], []
        slots_comp = ue.u64(bp + p_slots['offset'])
        a = bp + p_rs['offset']
        ad = ue.u64(a)
        cnt = ue.i32(a + 8)
        if not ad or cnt <= 0 or cnt > 64:
            return slots_comp, [], []
        raws = []
        for i in range(cnt):
            raw = ue.t.read(ad + i * 16, 16)
            if raw and len(raw) == 16:
                raws.append(raw)
        return slots_comp, raws, []
    except Exception:
        return None, [], []


def backpack_status(ue, g, spawner=None):
    """读取背包资源格：返回 (占用数, 总格数, [物品类名...])；失败返回 None"""
    slots_comp, raws, _ = _backpack_parts(ue, g)
    if not slots_comp or not raws:
        return None
    if spawner is None:
        return None
    ok, _err = spawner.ensure_hooked(g.pc)
    if not ok:
        return None
    uf = spawner.find_ufunc(slots_comp, 'GetSlotItem')
    if not uf:
        return None
    pb0 = spawner.page + sp.PARAMS_OFF
    used = 0
    names = []
    for raw in raws:
        pb = bytearray(0x28)
        pb[0:16] = raw
        struct.pack_into('<i', pb, 16, 0)
        if not spawner._call(slots_comp, uf, pb):
            continue
        r = spawner.tr.read(pb0 + 0x18, 8)
        if not r or len(r) < 8:
            continue
        it = struct.unpack('<Q', r)[0]
        if it:
            used += 1
            try:
                names.append(ue.class_name(it))
            except Exception:
                names.append('?')
    return used, len(raws), names


def clear_backpack(ue, g, spawner, mode='drop'):
    """v2.6：把背包「资源格」里的物品全部清出来。
    mode='drop'  → 调 SlotsComponent.ReleaseItem 把物品丢到脚边（真实掉落，可再捡起）
    mode='wipe'  → 调 SlotsComponent.DestroySlotItem 直接销毁（东西没了，慎用）
    返回 (处理数量, 说明文字)"""
    slots_comp, raws, _ = _backpack_parts(ue, g)
    if not slots_comp or not raws:
        return 0, t('没找到背包（请先进入存档）')
    ok, err = spawner.ensure_hooked(g.pc)
    if not ok:
        return 0, t('挂钩失败：%s') % err
    f_get = spawner.find_ufunc(slots_comp, 'GetSlotItem')
    f_rel = spawner.find_ufunc(slots_comp, 'ReleaseItem') if mode == 'drop' else spawner.find_ufunc(slots_comp, 'DestroySlotItem')
    if not f_get or not f_rel:
        return 0, t('找不到背包格子函数（游戏版本可能变了）')
    pb0 = spawner.page + sp.PARAMS_OFF
    n = 0
    bad = 0
    for raw in raws:
        pb = bytearray(0x30)
        pb[0:16] = raw
        struct.pack_into('<i', pb, 16, 0)
        if not spawner._call(slots_comp, f_get, pb):
            bad += 1
            continue
        r = spawner.tr.read(pb0 + 0x18, 8)
        it = struct.unpack('<Q', r)[0] if (r and len(r) == 8) else 0
        if not it:
            continue        # 空格子
        if mode == 'drop':
            pb2 = bytearray(0x30)
            pb2[0:16] = raw
            struct.pack_into('<Q', pb2, 0x10, it)   # Item
            pb2[0x18] = 0       # NewOwner
            pb2[0x19] = 0       # FromTool
            struct.pack_into('<f', pb2, 0x1c, 1.0)   # RandomForce
            pb2[0x20] = 1       # bUpdatePhysicsState
            okay = spawner._call(slots_comp, f_rel, pb2)
        else:
            pb2 = bytearray(0x20)
            pb2[0:16] = raw
            struct.pack_into('<Q', pb2, 0x10, it)
            okay = spawner._call(slots_comp, f_rel, pb2)
        if not okay:
            bad += 1
            continue
        # 确认格子已空
        time.sleep(0.05)
        pb3 = bytearray(0x28)
        pb3[0:16] = raw
        struct.pack_into('<i', pb3, 16, 0)
        if spawner._call(slots_comp, f_get, pb3):
            r3 = spawner.tr.read(pb0 + 0x18, 8)
            it3 = struct.unpack('<Q', r3)[0] if (r3 and len(r3) == 8) else 0
            if it3 == 0:
                n += 1
            else:
                bad += 1
    if n == 0 and bad == 0:
        return 0, t('背包里没有可清出的物品（8 个资源格都是空的）')
    tail = t('（%d 个没成功）') % bad if bad else ''
    if mode == 'drop':
        return n, t('✔ 已把背包里 %d 个物品丢到脚边%s') % (n, tail)
    return n, t('✔ 已销毁背包里 %d 个物品%s') % (n, tail)