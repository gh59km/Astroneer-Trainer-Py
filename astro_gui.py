# -*- coding: utf-8 -*-
"""
Astroneer 修改器 v2.6（图形界面版，PyQt5）
==========================================
双击运行（exe 或 python astro_gui.py），游戏里进入存档后自动连接。
v2.6：自由飞行全向跟随镜头 + 速度联动超级速度倍率 + 关飞行自动落地保护；
     回基地改落室外空地；吸取可按 资源矿/研究物/尸体背包/全部 筛选；
     任务一键完成；背包查看/清空（丢脚边/销毁）；HUD 加高度/速度；Tick 桩虚表残留自愈。
Tab「作弊」：13 个开关（含自由飞行）+ 9 个滑块 + 研究字节
Tab「强化」：生产机器免电+秒完成 / 研究速度倍率 / 太阳光强度倍率 / 风力强制最大 /
            创造模式总开关 / 喷气背包推力倍率 / 载具速度倍率
Tab「刷物品」：分类物品下拉 + 收藏夹 + 数量(1~50) + 打包 + 就近生成 + 快捷按钮（含载具）
Tab「工具」：保存位置 / 传送回去 / 回到传送前 / 向上飞 / 回基地 / 吸取附近资源 / 土壤拉满 /
            自定义坐标 / 多坐标书签 / 一键补满资源 / 一键备份存档 + 自动备份 / 状态 HUD
Tab「雷达」：全屏透明覆盖层 ESP（6 类目标 + 侧栏最近目标 + 只找指定资源）+ 目标列表双击传送
Tab「设置」：自定义热键 + 记住上次设置
底部「一键轻松预设」：一键开启一套平衡的爽玩配置。
退出或点“全部还原”时自动把各项属性恢复默认并还原虚表 / 补丁 / 解锁数组。
"""

import base64
import ctypes
import datetime
import json
import math
import os
import queue
import shutil
import struct
import sys
import threading
import time
import traceback
from ctypes import wintypes as w

import astro_cheats as ac
import astro_extra as ex
import astro_radar as rd
import astro_spawn as sp
from astro_i18n import t, LANG, is_en, save_lang, restart_app


def _app_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


CFG_FAV = os.path.join(_app_dir(), 'astro_favorites.json')
CFG_BM = os.path.join(_app_dir(), 'astro_bookmarks.json')
CFG_STATE = os.path.join(_app_dir(), 'astro_config.json')
ICON_B64 = 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAH2UlEQVR4nO2dXWxcVxHHZ84598ZeO/FHY8DNh1/6ZUugSihSVSiOkECgwqMRlfIAVKIvUIkHEBISlcUDSEXilSJV8FBExaIK8QAvIOrQh9AqpAKUNm1ClLZJGne9wV/r3b33nEFzz931er315+7dxZ7fyrJ3vZ//c2bmzNy7ZxDaC8LhgKBHUADTBmBGHyLxU/gz82eHfX32vTwQAWYUQN5tmgkjI0MD1eE+ACQAOpADolQlXl6+tbD5PzwYc3a31rFbkXi0+UUScmP3P0ygP4WEjyLig0hwkpTKARG/iYM2AAQICAQREb2HAP8hdBdc7F4p333rwroubBn5ukbbgbuc9fzEJnfPA0+gDr+JiJ9GNP5ZiIAvcBClr5F+Nh6H9A8gZwGc+xdR/KvVwp3nAe4uNiiwrTXsRCoFAOxuIHf8vi8p1fcjVOZhfihRYnHx+v3woErfDM80FpcAUCMq5I/ubHTD2ejHawtXnmvlMVqBOxQ/zI1NPat1+HQqfPqkyC8gALFGDlEl7sDZ6u+hVHhqdfXO/HYuCbcTv7//5Al9dPgFZcKz5KzzA4/Kux3RPmHd4TgeDFTGOBe9ZeOVc2sL11/byhJwa/FP3WuOjvwFTfAQuTgCgODgOvh2QjGiNs7FizZa+/xa8e1XP8wSWOhWAZdVDtXRoRfRhKn4KOLvGDRENlbKDOmg/3e546fHAX7rWundYgD8aid3fPKn2vQ9Ri6KAFSw8xcXPMoPgg5PKTz2gl+gJBN7gwtp9ieJr8qNTX1Bm74/pSsczvaEPUMRYhDE0cr3Sh+88WyzK8IWFqEHPvqJ17UOp9LVjqx09gcBIpFzJRcXHygV3nk/1d01uaCkruEG7pma0fpIKj4vM2tWIz+wNw143U5Kh4Oojn3Hrx2n67o3DMDZJEigDp7mh3C2J5JDmzRARHKk0HwdhiaGAebimvfBxmUn13ZMcOwfaW1B1pvtxYLS2lZXzq3OX/51WryLUwvwJoHqyGdQGQTgAofQXoi9CqEKPuuvfyRJY03jFUT96EbjEdqI4jFAwDPe4/iVUGoB/goC3u9LDS0TNGFfICbVYsTTg+Pjo7Ub2QIShz80NDHslDpBfCwFlEz/9uMDK+oBWx0+BXC7wElvfaZHIfQBqMEOvLDQCCqjAOo617NcRMXLHucXn0Ln4AM5KknCYFOZQWJv5rSo84gFdJaN+spqp7csQHxQ58ENsksM6AYNqosFdDkGbBgAcUDZIxbQSxYgJpA9YgGZI3lAj2fCkgh31wVJMa7TiAvqZQvg0pD4oM4ipYhetYABSQQyQWJATyGJWE8V4/hwpcTgTBELyByJAT1FUzVUfFDnweSbdjXkoHzWNMVYOS0lcyQG9BRNy9DkuxzdezeHgUTf9SAgMaDLSB6QORIDegrJA7KmKcZKDOgyEgMyR05N7DqNO59IDOjyMWGJAV1GBqDLiAvKHFmG9nI5Wr6i0dVlqJwXlz0SA7JGShG9RYsYUN8qWugIsgr6f4gBcliyY7C+DapLJtxlmr6o3bhZpZD9FzQkEehmJjzQcA+xgM4hq6Ce4kNqQWIB3dkrYvP/haxiAJFD5I1dxQI6Cjbty10fAB0A94ipigF0GJ7p5KqNC89kr+LlW68tEMJN9J2peI9d6RkAbdWAuOUYOVsqr5Tf8fLnnc+En3kmzYjdde5JBoBO9Id260+Jtki3Sh+4Wi9K8sK//LL/be0F34hTZj+0WwNSDlETOboEcDGCmaQDbVoLmvPb18e2ct7ZmOOE1Ig6AzobzSV/zc9v6KCR/r4vHJucfF0H/Q+Sjbl7qAxEeyBuPkhxtLq8dHty7ear79UOvNQEJpie1gBXK2SjX3BzSjaaWnFOLri/C4FTKkBw0UuJ+N79NHVRmkuaEaMrXH3eRaXbyS7rSW9EYd+gBorLNi6v/CTxNvmpehfORhdD3FCgWLy6ZOPKD0FpDtlOAjLuM/gCd9PTcbXy8+KN82/ADHcqnK1P7M15F5tHPm/HHnr8D0Hf8JddXIkBpZveniCyqENto9IVe+fNMwvf+uoqzM6mfYg9m4NsPk+cF6wtvv8NWy1dQxMaHkWxBNztzOe2tkg2Wq2s3n1iYeHKMsz6YWmUu9Uqx8HsZVy5fbFQXil8xcWVRdQ8CPXO2cJ2EFjfqYRUZW3pycUb5y/5wLvuempsUfrxTSdHJ6YfMUfHXjSmb8LZagxA3N5QSkatocTtmNCQjZbjcvGpwtt//g1MTxuYS7rnbWJrIdN4MHrykRPB0Md+acLBzzkXAzkXIyZNPmUgPETschC1MiHYaunf8Vrxa4Vrf724lfiwMwHr7VdxbPLx72qT+742fSPkB4JvJ0AuaRyq81mINQff84trPAZVADauRC4uPzd/5/IPoHh1qTaBt3qinQpWP11u5N7HTgXHRr+tgvCc0kfGeWsD4p72xO3mk/dzkDvNky/pK0RU3HkqudHG5SXnopeqpcLP/nv9lX/6u3KBc7PPb2Z3M7ZhRIdOf3zkSP/EF9EEZxHVGUA1gYgjvjfcwR4DcnaZgG6Cc5eI7FxUKf7x7rW/vdugkdupCHtxGZgkE02mNTj+yeP9g6MnAU3t9IoDiSUbmXjxxvz1vxeSDqk1EuE5w91+1rcLTAJMWlY9lMzM6ESDfZxh2K6gmT4Pp9mHgXxtlu/b1/4P8/G2B6owrk4AAAAASUVORK5CYII='   # 窗口图标（PNG，base64），打包时由 build 脚本注入


def _load_json(path, default):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def _save_json(path, data):
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        return True
    except Exception:
        return False

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
user32 = ctypes.WinDLL('user32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)
psapi.EnumProcesses.argtypes = [ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD)]
psapi.EnumProcesses.restype = w.BOOL
psapi.GetModuleBaseNameW.argtypes = [w.HANDLE, w.HMODULE, w.LPWSTR, w.DWORD]
psapi.GetModuleBaseNameW.restype = w.DWORD


class MSG(ctypes.Structure):
    _fields_ = [('hwnd', w.HWND), ('message', w.UINT), ('wParam', w.WPARAM), ('lParam', w.LPARAM),
                ('time', w.DWORD), ('pt_x', w.LONG), ('pt_y', w.LONG)]


def find_game_pid():
    """枚举进程，找到 Astro-Win64-Shipping.exe 的 PID。"""
    arr = (w.DWORD * 4096)()
    need = w.DWORD()
    if not psapi.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(need)):
        return 0
    n = need.value // ctypes.sizeof(w.DWORD)
    for i in range(n):
        pid = arr[i]
        if pid <= 4:
            continue
        h = k32.OpenProcess(0x0410, False, pid)   # QUERY_INFORMATION | VM_READ
        if not h:
            continue
        buf = ctypes.create_unicode_buffer(260)
        psapi.GetModuleBaseNameW(h, None, buf, 260)
        k32.CloseHandle(h)
        if buf.value.lower() == 'astro-win64-shipping.exe':
            return pid
    return 0


def pid_alive(pid):
    if not pid:
        return False
    h = k32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    k32.CloseHandle(h)
    return True


# ===================================================================== 后台工作线程
class CheatWorker(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.lock = threading.Lock()
        self.opt = {}             # 当前勾选的作弊项
        self.bytes_val = None     # 锁定的研究字节数
        self.applied = {}         # 曾经生效过的项（退出时据此还原）
        self.prev_opt = {}        # 上一拍的选项（用于检测“取消勾选”并还原）
        self.status = t('正在查找游戏进程…')
        self.spawn_q = queue.Queue()
        self.spawn_reply = queue.Queue()
        self.req_q = queue.Queue()       # 快捷工具请求
        self.req_reply = queue.Queue()   # (ok, msg, extra)
        self.restore_req = False
        self.reconnect_req = False
        self.stop_flag = False
        self.ue = None
        self.g = None
        self.spawner = None
        self.ws = ex.WorldScan()
        self.pid = 0
        self.saved_pos = None
        self.prev_pos = None      # 传送前的位置（“回到传送前”用）
        self.tp_pos = None
        self.tp_ticks = 0
        self.hud = {}             # 状态 HUD 数据（pos / ox / hp / pw ...）
        self.fly_pos = None       # 自由飞行：锁定的三维目标位置（cm）
        self._fly_t = None        # 自由飞行：上一拍时间戳
        self.fall_guard_until = 0.0   # v2.6：临时落地保护到期时间戳（0=未开启）
        self._fg_prev_z = None
        self._fg_stable = 0
        self._home_pending = None     # v2.6：回基地后等待落地，记录地表高度用
        self.home_dz = None           # v2.6：实测「地表相对庇护所根节点的高度」

    def _disconnect(self):
        try:
            if self.spawner:
                self.spawner.unhook(write_back=True)
        except Exception:
            pass
        self.spawner = None
        self.ue = None
        self.g = None
        self.pid = 0
        self.ws.clear()
        self.saved_pos = None
        self.prev_pos = None
        self.tp_ticks = 0
        self.hud = {}
        self.fly_pos = None
        self._fly_t = None
        self.fall_guard_until = 0.0
        self._fg_prev_z = None
        self._fg_stable = 0
        self._home_pending = None

    def _update_hud(self):
        """每秒若干次读取状态数据，供“状态 HUD”小面板显示。"""
        try:
            ue, g = self.ue, self.g
            if ue is None or g is None or not g.ok:
                self.hud = {}
                return
            pos = ex.get_pos(ue, g)
            ox = ue.f32p(g.pawn, 'OxygenLevel', -1.0)
            hp = ue.f32p(g.pawn, 'Health', -1.0)
            mhp = ue.f32p(g.pawn, 'MaxHealth', -1.0)
            pw = ue.f32p(g.bpow, 'CurrentCharge', -1.0) if g.bpow else -1.0
            pcap = ue.f32p(g.bpow, 'StorageCapacity', -1.0) if g.bpow else -1.0
            spd = -1.0
            try:
                if g.mc:
                    vp = ue.prop(g.mc, 'Velocity')
                    if vp:
                        vraw = ue.t.read(g.mc + vp['offset'], 12)
                        if vraw:
                            vx, vy, vz = struct.unpack('<3f', vraw)
                            spd = (vx * vx + vy * vy + vz * vz) ** 0.5 / 100.0   # m/s
            except Exception:
                pass
            self.hud = {'pos': pos, 'ox': ox, 'hp': hp, 'mhp': mhp, 'pw': pw, 'pcap': pcap,
                        'spd': spd, 't': time.time()}
        except Exception:
            pass

    def _flight_step(self):
        """自由飞行 v2.6（全向 · 跟随镜头）：
        · 重力只降到 2.0（方向不变 → 镜头不歪），每 ~0.06s 把角色写回 fly_pos 并清零速度 → 悬停
        · W/S 沿镜头前方向（含俯仰，抬头 W 就往斜上方飞）/ A/D 沿镜头右方向平移
        · 空格 上升 / Ctrl 下降（沿重力反方向）
        · 飞行速度 = 800 × 「超级速度」倍率（加速 20× → 16000 cm/s）
        · 松开所有键 = 原地悬停；被地形顶起 / 传送后按当前位置重新对齐"""
        try:
            with self.lock:
                fl = bool(self.opt.get('flight'))
                spd_mult = float(self.opt.get('speed') or 1.0)
            if not fl:
                self.fly_pos = None
                self._fly_t = None
                return
            ue, g = self.ue, self.g
            if ue is None or g is None or not g.ok or not ex.is_free(ue, g):
                self.fly_pos = None      # 坐在座椅/载具里：停止接管，回来时按当前位置重新对齐
                return
            pos = ex.get_pos(ue, g)
            if not pos:
                return
            now = time.time()
            dt = now - self._fly_t if self._fly_t else 0.06
            self._fly_t = now
            dt = max(0.01, min(dt, 0.15))
            if self.fly_pos is None:
                self.fly_pos = [pos[0], pos[1], pos[2]]
            else:
                dx = pos[0] - self.fly_pos[0]
                dy = pos[1] - self.fly_pos[1]
                dz = pos[2] - self.fly_pos[2]
                if dx * dx + dy * dy + dz * dz > 250.0 * 250.0:   # 被地形顶起 / 传送后重新对齐
                    self.fly_pos = [pos[0], pos[1], pos[2]]
            v = 800.0 * max(0.2, min(20.0, spd_mult)) * dt
            ax = ex.read_cam_axes(ue, g)
            if ax:
                fwd, right, _cup = ax
            else:
                fwd, right = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
            up = ex.gravity_up(ue, g)
            mx = my = mz = 0.0
            if user32.GetAsyncKeyState(0x57) & 0x8000:              # W：朝镜头前方飞
                mx += fwd[0]; my += fwd[1]; mz += fwd[2]
            if user32.GetAsyncKeyState(0x53) & 0x8000:              # S：朝镜头后方退
                mx -= fwd[0]; my -= fwd[1]; mz -= fwd[2]
            if user32.GetAsyncKeyState(0x44) & 0x8000:              # D：右
                mx += right[0]; my += right[1]; mz += right[2]
            if user32.GetAsyncKeyState(0x41) & 0x8000:              # A：左
                mx -= right[0]; my -= right[1]; mz -= right[2]
            if user32.GetAsyncKeyState(0x20) & 0x8000:              # 空格：上升
                mx += up[0]; my += up[1]; mz += up[2]
            if (user32.GetAsyncKeyState(0xA2) & 0x8000) or (user32.GetAsyncKeyState(0x11) & 0x8000):
                mx -= up[0]; my -= up[1]; mz -= up[2]               # 左 Ctrl / 右 Ctrl：下降
            L = (mx * mx + my * my + mz * mz) ** 0.5
            if L > 1e-3:                                           # 斜向不叠加加速：归一化后再乘速度
                self.fly_pos[0] += mx / L * v
                self.fly_pos[1] += my / L * v
                self.fly_pos[2] += mz / L * v
            ex.set_pos(ue, g, (self.fly_pos[0], self.fly_pos[1], self.fly_pos[2]))
            if g.mc:
                vp = ue.prop(g.mc, 'Velocity')
                if vp:
                    ue.t.write(g.mc + vp['offset'], struct.pack('<3f', 0.0, 0.0, 0.0))   # 速度清零（悬停不漂）
        except Exception:
            pass

    def _start_fall_guard(self, seconds=30.0):
        """v2.6：开启临时落地保护（关飞行 / 回基地传送后使用）"""
        self.fall_guard_until = time.time() + seconds
        self._fg_prev_z = None
        self._fg_stable = 0

    def _fall_guard_tick(self, opt):
        """落地保护：每拍把「摔落伤害速度阈值」拉到极大 → 从高空落下不掉血；
        位置连续 2 拍不变（已落地）或超时 → 自动还原成默认阈值。"""
        try:
            ue, g = self.ue, self.g
            if ue is None or g is None or not g.ok or not g.mc:
                self.fall_guard_until = 0.0
                return
            if opt.get('nofall'):
                self.fall_guard_until = 0.0
                self._fg_prev_z = None
                return
            if time.time() > self.fall_guard_until:
                self._end_fall_guard(opt)
                return
            ex.set_fall_guard(ue, g, True)
            if self.tp_ticks > 0:        # 还在连续写传送坐标：不算落地
                self._fg_prev_z = None
                self._fg_stable = 0
                return
            pos = ex.get_pos(ue, g)
            if pos:
                z = pos[2]
                if self._fg_prev_z is not None and abs(z - self._fg_prev_z) < 2.0:
                    self._fg_stable += 1
                else:
                    self._fg_stable = 0
                self._fg_prev_z = z
                if self._fg_stable >= 2:
                    if self._home_pending is not None:
                        try:
                            dz = z - self._home_pending[2]
                            if 50.0 < dz < 5000.0:
                                self.home_dz = dz      # 记住这个庇护所周围的地表高度（本次运行有效）
                        except Exception:
                            pass
                        self._home_pending = None
                    self._end_fall_guard(opt)
        except Exception:
            pass

    def _end_fall_guard(self, opt):
        self.fall_guard_until = 0.0
        self._fg_prev_z = None
        self._fg_stable = 0
        try:
            if not (opt or {}).get('nofall') and self.ue is not None and self.g is not None and self.g.ok:
                ex.set_fall_guard(self.ue, self.g, False)
        except Exception:
            pass

    def _try_connect(self, pid):
        ue = ac.connect(pid)
        g = ac.Game(ue)
        self.ue, self.g, self.pid = ue, g, pid
        self.spawner = sp.Spawner(ue, pid)

    def _drain_spawns(self, in_world):
        while True:
            try:
                item = self.spawn_q.get_nowait()
            except queue.Empty:
                break
            name, cls, count, packaged = item[0], item[1], item[2], item[3]
            near = bool(item[4]) if len(item) > 4 else False
            if not in_world or not self.g.ok:
                self.spawn_reply.put((False, t('%s：还没进入存档') % name))
                continue
            try:
                ok, msg = self.spawner.spawn_by_classname(
                    self.g.pc, self.g.pawn, cls, packaged=packaged, count=count, near=near)
                if near and ok:
                    msg += t('（脚边）')
                self.spawn_reply.put((ok, '%s：%s' % (name, msg)))
            except Exception as e:
                self.spawn_reply.put((False, t('%s：出错 %s') % (name, e)))

    def _drain_requests(self, in_world):
        while True:
            try:
                req = self.req_q.get_nowait()
            except queue.Empty:
                break
            kind = req if isinstance(req, str) else req[0]
            if not in_world or not self.g.ok:
                self.req_reply.put((False, t('还没进入存档'), None))
                continue
            try:
                if kind == 'topup':
                    n = ex.topup_all_items(self.ue, self.ws)
                    if n > 0:
                        self.req_reply.put((True, t('✔ 已补满 %d 个资源格') % n, None))
                    else:
                        self.req_reply.put((False, t('没有可补满的资源格（先往背包里放点资源）'), None))
                elif kind == 'savepos':
                    pos = ex.get_pos(self.ue, self.g)
                    if pos:
                        self.saved_pos = pos
                        self.req_reply.put((True, t('✔ 已保存坐标 (%.0f, %.0f, %.0f)') % pos, None))
                    else:
                        self.req_reply.put((False, t('读取坐标失败'), None))
                elif kind == 'getpos':
                    pos = ex.get_pos(self.ue, self.g)
                    if pos:
                        self.req_reply.put((True, t('✔ 已读取当前位置'), pos))
                    else:
                        self.req_reply.put((False, t('读取坐标失败'), None))
                elif kind == 'tp':
                    if self.saved_pos is None:
                        self.req_reply.put((False, t('还没保存坐标，先点“保存位置”'), None))
                    elif not ex.is_free(self.ue, self.g):
                        self.req_reply.put((False, t('你正坐在座椅/载具里，请先起身（按 E）再传送'), None))
                    else:
                        cur = ex.get_pos(self.ue, self.g)
                        if cur:
                            self.prev_pos = cur
                        self.tp_pos = self.saved_pos
                        self.tp_ticks = 12
                        self.req_reply.put((True, t('✔ 正在传送回保存点…（可点“回到传送前”返回）'), None))
                elif kind == 'tpback':
                    if self.prev_pos is None:
                        self.req_reply.put((False, t('还没有“传送前”记录：先传送一次（书签/保存点/自定义坐标）再来'), None))
                    elif not ex.is_free(self.ue, self.g):
                        self.req_reply.put((False, t('你正坐在座椅/载具里，请先起身（按 E）再传送'), None))
                    elif ex.set_pos(self.ue, self.g, self.prev_pos):
                        tgt = self.prev_pos
                        cur = ex.get_pos(self.ue, self.g)
                        if cur:
                            self.prev_pos = cur
                        self.req_reply.put((True, t('✔ 已回到传送前的位置 (%.0f, %.0f, %.0f)') % tgt, None))
                    else:
                        self.req_reply.put((False, t('传送失败'), None))
                elif kind == 'addbm':
                    pos = ex.get_pos(self.ue, self.g)
                    if pos:
                        nm = req[1] if len(req) > 1 and req[1] else ''
                        self.req_reply.put((True, t('✔ 已记录书签'), ('bm', nm, pos[0], pos[1], pos[2])))
                    else:
                        self.req_reply.put((False, t('读取坐标失败'), None))
                elif kind == 'flyup':
                    if not ex.is_free(self.ue, self.g):
                        self.req_reply.put((False, t('你正坐在座椅/载具里，请先起身（按 E）再上升'), None))
                    else:
                        cur = ex.get_pos(self.ue, self.g)
                        if cur:
                            self.prev_pos = cur
                        if ex.fly_up(self.ue, self.g, 3000.0):
                            self.req_reply.put((True, t('✔ 已向上飞 30 米'), None))
                        else:
                            self.req_reply.put((False, t('上升失败'), None))
                elif kind == 'setpos':
                    x, y, z = req[1], req[2], req[3]
                    cur = ex.get_pos(self.ue, self.g)
                    if ex.set_pos(self.ue, self.g, (x, y, z)):
                        if cur:
                            self.prev_pos = cur
                        self.req_reply.put((True, t('✔ 已传送到 (%.0f, %.0f, %.0f)（可点“回到传送前”返回）') % (x, y, z), None))
                    elif not ex.is_free(self.ue, self.g):
                        self.req_reply.put((False, t('你正坐在座椅/载具里，请先起身（按 E）再传送'), None))
                    else:
                        self.req_reply.put((False, t('传送失败'), None))
                elif kind == 'gohome':
                    if not ex.is_free(self.ue, self.g):
                        self.req_reply.put((False, t('你正坐在座椅/载具里，请先起身（按 E）再传送'), None))
                    else:
                        res = ex.find_nearest_shelter(self.ue, self.g)
                        if not res:
                            self.req_reply.put((False, t('没找到已加载的庇护所（Shelter）'), None))
                        else:
                            (sx, sy, sz), cn = res
                            cur = ex.get_pos(self.ue, self.g)
                            tgt = ex.gohome_target((sx, sy, sz), self.home_dz)      # v2.6：落在庇护所旁边的室外空地
                            if ex.set_pos(self.ue, self.g, tgt):
                                if cur:
                                    self.prev_pos = cur
                                self.tp_pos = tgt
                                self.tp_ticks = 4
                                self._home_pending = (sx, sy, sz)
                                self._start_fall_guard(12.0)                       # 落地保护，落地后自动还原
                                self.req_reply.put((True, t('✔ 已回到最近的庇护所（%s）旁的空地（自动落地，不掉血），可点「↩ 回到传送前」撤回') % cn, None))
                            else:
                                self.req_reply.put((False, t('传送失败'), None))
                elif kind == 'vacuum':
                    r_m = float(req[1]) if len(req) > 1 else 30.0
                    mode = req[2] if len(req) > 2 else 'resource'
                    if not ex.is_free(self.ue, self.g):
                        self.req_reply.put((False, t('你正坐在座椅/载具里：先起身（按 E / F）再吸取，不然东西会塞进载具里'), None))
                    else:
                        n, bad = ex.vacuum_resources(self.ue, self.g, r_m, spawner=self.spawner, mode=mode)
                        what = {'resource': t('资源矿'), 'research': t('研究物'), 'corpse': t('尸体/遗失背包'), 'all': t('目标')}.get(mode, t('资源矿'))
                        if n > 0:
                            tail = t('（%d 个没搬动）') % bad if bad else ''
                            self.req_reply.put((True, t('✔ 已把 %d 个%s搬到脚前%s，走近按 E 捡起') % (n, what, tail), None))
                        else:
                            self.req_reply.put((False, t('半径 %.0f 米内没有可吸取的%s') % (r_m, what), None))
                elif kind == 'missions':
                    n, msg = ex.complete_missions(self.ue, self.g, self.spawner)
                    self.req_reply.put((n > 0, msg, None))
                elif kind == 'bag_status':
                    st = ex.backpack_status(self.ue, self.g, self.spawner)
                    if not st:
                        self.req_reply.put((False, t('读取背包失败（请先进入存档）'), None))
                    else:
                        extra_txt = ('（%s）' % '、'.join(st[2])) if st[2] else ''
                        self.req_reply.put((True, t('背包资源格：已用 %d / %d %s') % (st[0], st[1], extra_txt), None))
                elif kind == 'bag_clear':
                    mode = req[1] if len(req) > 1 else 'drop'
                    n, msg = ex.clear_backpack(self.ue, self.g, self.spawner, mode)
                    self.req_reply.put((n > 0, msg, None))
                elif kind == 'mission_status':
                    st = ex.missions_status(self.ue, self.g)
                    if st is None:
                        self.req_reply.put((False, t('读取任务状态失败（请先进入存档）'), None))
                    else:
                        ids = ex.missions_active_ids(self.ue, self.g, limit=8)
                        self.req_reply.put((True, t('当前活跃任务 %d 个 / 已完成 %d 个%s') % (
                            st[0], st[1], (t('（如：%s）') % '、'.join(ids)) if ids else ''), None))
                elif kind == 'soil':
                    ok2, msg2 = ex.soil_fill(self.ue, self.g)
                    self.req_reply.put((ok2, msg2, None))
            except Exception as e:
                self.req_reply.put((False, t('出错 %s') % e, None))

    def run(self):
        while not self.stop_flag:
            try:
                if self.reconnect_req:
                    self.reconnect_req = False
                    self._disconnect()
                if self.ue is None:
                    pid = find_game_pid()
                    if not pid:
                        self.status = t('未找到游戏进程：请先打开游戏并进入存档')
                        time.sleep(1.0)
                        continue
                    try:
                        self._try_connect(pid)
                        self.status = t('已连接（PID %d），等待进入存档…') % pid
                    except Exception as e:
                        self.status = t('连接失败：%s（请确认以管理员身份运行）') % e
                        time.sleep(2.0)
                        continue

                if not pid_alive(self.pid):
                    self._disconnect()
                    self.status = t('游戏已退出，等待重新启动…')
                    time.sleep(1.0)
                    continue

                try:
                    ok = self.g.refresh()
                except Exception:
                    ok = False

                if not ok:
                    self.status = t('已连接（PID %d）—— 请在游戏里进入存档…') % self.pid
                    self._drain_spawns(False)
                    self._drain_requests(False)
                    time.sleep(0.4)
                    continue

                if self.restore_req:
                    self.restore_req = False
                    if self.applied:
                        if self.prev_opt.get('flight') and not self.opt.get('flight'):
                            self._start_fall_guard(30.0)     # v2.6：还原时正开着飞行 → 先给落地保护
                        ac.restore(self.ue, self.g, self.applied, self.ws)
                        self.applied = {}
                        self.prev_opt = {}

                with self.lock:
                    opt = dict(self.opt)
                    bv = self.bytes_val
                if bv:
                    opt['bytes'] = bv

                # 取消勾选的项：把对应属性还原成默认值
                # （值一律按 True 传给 restore，避免有人传入 False 时被 restore 的 if opt.get(k) 跳过）
                off_keys = {k: True for k in self.prev_opt if k not in opt}
                if off_keys:
                    ac.restore(self.ue, self.g, off_keys, self.ws)
                flight_off_now = bool(self.prev_opt.get('flight')) and not opt.get('flight')
                self.prev_opt = opt

                if opt:
                    ac.apply_once(self.ue, self.g, opt, self.ws)
                    self.applied.update(opt)

                # 自由飞行：以 ~0.06s 的快节奏把位置锁住（主循环其余部分仍保持 0.25s 拍）
                if opt.get('flight'):
                    t_fly_end = time.time() + 0.24
                    while time.time() < t_fly_end and not self.stop_flag:
                        self._flight_step()
                        time.sleep(0.06)
                else:
                    # v2.6：刚关掉「自由飞行」→ 自动开启落地保护（从高空掉下来也不掉血，落地后自动还原）
                    if flight_off_now and not opt.get('nofall'):
                        self._start_fall_guard(30.0)
                    self.fly_pos = None
                    self._fly_t = None

                # 传送：连续写 12 拍坐标（约 3 秒）
                if self.tp_ticks > 0 and self.tp_pos is not None:
                    ex.set_pos(self.ue, self.g, self.tp_pos)
                    self.tp_ticks -= 1

                # v2.6：落地保护（关飞行 / 回基地后）：每拍写阈值 → 落地 / 超时自动还原
                if self.fall_guard_until:
                    self._fall_guard_tick(opt)

                try:
                    self._update_hud()
                except Exception:
                    pass
                self.status = t('已连接（PID %d）· 已进入存档') % self.pid
                self._drain_spawns(True)
                self._drain_requests(True)
                # 性能：有激活项时 0.25s 一拍，闲置时放宽到 0.4s；自由飞行时上面刚睡过 0.24s，这里只补 0.06s
                time.sleep(0.06 if opt.get('flight') else (0.25 if opt else 0.4))
            except Exception:
                self.status = t('运行出错：') + traceback.format_exc().splitlines()[-1]
                time.sleep(0.5)

        # ---- 退出前还原 ----
        try:
            if self.ue is not None and self.g is not None:
                self.g.refresh()
                if self.g.ok and self.applied:
                    ac.restore(self.ue, self.g, self.applied, self.ws)
                if self.g.ok and self.fall_guard_until:
                    ex.set_fall_guard(self.ue, self.g, False)
                if self.spawner:
                    self.spawner.unhook(write_back=True)
        except Exception:
            pass


# ===================================================================== 界面样式
QSS = """
* { outline: none; }
QWidget { background: #0e1524; color: #e8eefb; font-family: "Microsoft YaHei UI", "Segoe UI"; font-size: 13px; }
QWidget#root { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0b1220, stop:0.5 #111c33, stop:1 #0c1526); }
QLabel#title { font-size: 19px; font-weight: 700; color: #8fd3ff; }
QLabel#badge { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3b82f6, stop:1 #1d4ed8);
               color: white; font-size: 11px; font-weight: 700; border-radius: 8px; padding: 2px 9px; }
QLabel#status { color: #7fb3ff; font-weight: 600; }
QLabel#hint { color: #7f8ea9; font-size: 11px; }
QLabel#msg { color: #fbbf24; }
QGroupBox { background: #131c2e; border: 1px solid #22304b; border-radius: 10px;
            margin-top: 16px; padding: 14px 8px 8px 8px; font-weight: 700; color: #7fb0ff; }
QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 12px; padding: 0 6px; }
QCheckBox { spacing: 7px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #3d4d6e; border-radius: 4px; background: #0b1220; }
QCheckBox::indicator:hover { border-color: #60a5fa; }
QCheckBox::indicator:checked { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #60a5fa, stop:1 #2563eb);
                               border: 1px solid #7cc0ff; }
QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3b82f6, stop:1 #1d4ed8);
              border: 1px solid #4f8df0; border-radius: 7px; padding: 6px 13px; color: white; font-weight: 600; }
QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #60a5fa, stop:1 #2563eb); }
QPushButton:pressed { background: #1e40af; }
QPushButton:disabled { background: #1f2937; color: #6b7280; border-color: #374151; }
QPushButton#gray { background: #1c2740; border: 1px solid #2f4266; color: #cfe0ff; }
QPushButton#gray:hover { background: #24334f; border-color: #4a6aa3; }
QPushButton#gray:pressed { background: #16203a; }
QPushButton#hero { padding: 8px 18px; font-size: 14px; }
QComboBox, QSpinBox, QLineEdit, QKeySequenceEdit {
    background: #0b1220; border: 1px solid #2c3b59; border-radius: 6px; padding: 4px 8px; color: #e8eefb;
    selection-background-color: #2563eb; }
QComboBox:hover, QSpinBox:hover, QLineEdit:hover { border-color: #4a6aa3; }
QComboBox:focus, QSpinBox:focus, QLineEdit:focus { border-color: #60a5fa; }
QComboBox::drop-down { border: none; width: 18px; }
QComboBox QAbstractItemView { background: #0f1828; color: #e8eefb; border: 1px solid #2c3b59;
                              selection-background-color: #2563eb; }
QSlider::groove:horizontal { height: 5px; background: #24304a; border-radius: 3px; }
QSlider::sub-page:horizontal { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #22d3ee, stop:1 #3b82f6);
                               border-radius: 3px; }
QSlider::handle:horizontal { width: 14px; height: 14px; margin: -5px 0; border-radius: 7px;
                             background: #dbeafe; border: 2px solid #3b82f6; }
QSlider::handle:horizontal:hover { background: #ffffff; }
QTabWidget::pane { border: 1px solid #22304b; border-radius: 10px; top: -1px; background: #101828; }
QTabBar::tab { background: transparent; color: #8fa3c4; padding: 7px 16px; margin-right: 4px;
               border-radius: 8px; font-weight: 600; }
QTabBar::tab:hover { background: #1a2740; color: #cfe0ff; }
QTabBar::tab:selected { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3b82f6, stop:1 #1d4ed8);
                        color: white; }
QListWidget { background: #0b1220; border: 1px solid #22304b; border-radius: 8px; color: #dbe6fa; }
QListWidget::item { padding: 4px 6px; border-radius: 4px; }
QListWidget::item:hover { background: #17243c; }
QListWidget::item:selected { background: #2563eb; color: white; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: #2c3b59; border-radius: 4px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""


def main():
    from PyQt5.QtCore import Qt, QTimer, QAbstractNativeEventFilter, QPointF, QRectF
    from PyQt5.QtGui import QPainter, QColor, QPen, QFont, QKeySequence, QIcon, QPixmap
    from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                                 QGridLayout, QGroupBox, QCheckBox, QLabel,
                                 QPushButton, QSlider, QComboBox, QSpinBox,
                                 QLineEdit, QMessageBox, QTabWidget, QListWidget,
                                 QKeySequenceEdit, QSizePolicy)

    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    try:
        if ICON_B64:
            _pm = QPixmap()
            _pm.loadFromData(base64.b64decode(ICON_B64))
            app.setWindowIcon(QIcon(_pm))
    except Exception:
        pass

    class I18nComboBox(QComboBox):
        """下拉框：显示翻译后的文字，但 currentText() 仍返回中文原文（供内部逻辑当 key 用）。"""

        def addItem(self, text, userData=None):
            data = text if userData is None else userData
            super().addItem(t(text), data)

        def addItems(self, texts):
            for _x in texts:
                self.addItem(_x)

        def setCurrentText(self, text):
            i = self.findData(text)
            if i >= 0:
                self.setCurrentIndex(i)
            else:
                super().setCurrentText(t(text))

        def currentText(self):
            d = self.itemData(self.currentIndex())
            if isinstance(d, str) and d:
                return d
            return super().currentText()

    worker = CheatWorker()
    worker.start()
    radar = rd.RadarWorker(worker)
    radar.start()

    win = QWidget()
    win.setObjectName('root')
    win.setWindowTitle(t('Astroneer 修改器 v2.7'))
    win.setFixedWidth(860 if LANG == 'zh' else 920)
    win.setStyleSheet(QSS)
    lay = QVBoxLayout(win)
    lay.setContentsMargins(16, 12, 16, 12)
    lay.setSpacing(8)

    # ---------- 顶部状态 ----------
    top = QHBoxLayout()
    top.setSpacing(8)
    title_lbl = QLabel(t('✦ ASTRONEER 修改器'))
    title_lbl.setObjectName('title')
    top.addWidget(title_lbl)
    ver_lbl = QLabel('v2.7')
    ver_lbl.setObjectName('badge')
    top.addWidget(ver_lbl)
    top.addSpacing(8)
    status_lbl = QLabel(worker.status)
    status_lbl.setObjectName('status')
    # 英文状态串更长：让它自己裁切，别把左边标题挤掉
    status_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    status_lbl.setMinimumWidth(70)
    top.addWidget(status_lbl, 1)
    top_cb = QCheckBox(t('窗口置顶'))
    top.addWidget(top_cb)
    btn_re = QPushButton(t('重新连接'))
    btn_re.setObjectName('gray')
    btn_re.clicked.connect(lambda: setattr(worker, 'reconnect_req', True))
    top.addWidget(btn_re)

    # 界面语言（v2.7）：中 / 英 切换，写进 astro_config.json 并重启生效
    lang_box = QComboBox()
    lang_box.addItem('中文', 'zh')
    lang_box.addItem('English', 'en')
    lang_box.setCurrentIndex(0 if LANG == 'zh' else 1)
    lang_box.setFixedWidth(96)
    lang_box.setToolTip(t('界面语言（Language）'))
    top.addWidget(lang_box)

    def on_lang_changed(*_):
        want = lang_box.currentData()
        if want == LANG:
            return
        save_lang(want)
        restart_app()

    lang_box.currentIndexChanged.connect(on_lang_changed)
    lay.addLayout(top)

    tabs = QTabWidget()
    lay.addWidget(tabs)

    # ============================================================ Tab 1 作弊
    tab1 = QWidget()
    v1 = QVBoxLayout(tab1)
    v1.setContentsMargins(10, 10, 10, 10)
    v1.setSpacing(4)

    gb_sw = QGroupBox(t('作弊开关（勾选立刻生效，取消自动还原）'))
    gl = QGridLayout(gb_sw)
    gl.setContentsMargins(12, 14, 12, 8)
    gl.setHorizontalSpacing(24)
    gl.setVerticalSpacing(5)
    sw_vars = {}
    switches = [
        ('god', t('无敌（无限生命）')),
        ('oxygen', t('无限氧气')),
        ('power', t('无限能量（电池/变形枪/滑板）')),
        ('nofall', t('无摔落伤害')),
        ('craft', t('免费+秒造物品（背包打印机）')),
        ('worldprint', t('全部打印机免费+秒造（基地机器）')),
        ('jetpack', t('无限燃料（喷气背包/推进器/载具）')),
        ('hardness', t('无视地形硬度（硬土随便挖）')),
        ('day', t('永久白天（锁太阳）')),
        ('storm', t('关闭风暴')),
        ('autofill', t('自动回氧/回电（低于35%补满）')),
        ('unlock', t('解锁全部图纸（研究目录）')),
        ('flight', t('自由飞行（WASD 朝镜头方向全向飞 · 空格升 / Ctrl降 · 松开悬停）')),
    ]
    for i, (key, text) in enumerate(switches):
        cb = QCheckBox(text)
        sw_vars[key] = cb
        gl.addWidget(cb, i // 2, i % 2)
    v1.addWidget(gb_sw)

    gb_sl = QGroupBox(t('数值调节（先勾“启用”，再拖滑块）'))
    gl = QGridLayout(gb_sl)
    gl.setContentsMargins(12, 14, 12, 8)
    gl.setHorizontalSpacing(8)
    gl.setVerticalSpacing(4)
    left_specs = [
        ('jump', t('超级跳 倍率'), 10, 200, 10, 30, 1),
        ('speed', t('超级速度 倍率'), 10, 200, 10, 30, 1),
        ('gravity', t('低重力 倍率'), 5, 2000, 100, 50, 2),
        ('gamespeed', t('游戏速度 倍率'), 2, 200, 10, 20, 1),
        ('light', t('灯光强度 倍率'), 25, 2000, 100, 200, 2),
    ]
    right_specs = [
        ('terrain', t('挖掘强度 倍率'), 10, 200, 10, 30, 1),
        ('brush', t('笔刷大小 倍率'), 5, 200, 10, 20, 1),
        ('range', t('作用范围 倍率'), 10, 200, 10, 20, 1),
        ('oxygenuse', t('氧气消耗 倍率'), 5, 100, 100, 50, 2),
    ]
    slider_widgets = {}

    def add_slider(spec, row, col0):
        key, label, lo, hi, div, default, nd = spec
        gl.addWidget(QLabel(label), row, col0)
        sl = QSlider(Qt.Horizontal)
        sl.setRange(lo, hi)
        sl.setValue(default)
        sl.setFixedWidth(125)
        gl.addWidget(sl, row, col0 + 1)
        vl = QLabel(('%.*f' % (nd, default / div)))
        vl.setFixedWidth(44)
        gl.addWidget(vl, row, col0 + 2)
        en = QCheckBox(t('启用'))
        gl.addWidget(en, row, col0 + 3)
        slider_widgets[key] = (en, sl, vl, div, nd)

    for r, spec in enumerate(left_specs):
        add_slider(spec, r, 0)
    for r, spec in enumerate(right_specs):
        add_slider(spec, r, 4)
    gl.setColumnMinimumWidth(4, 86)
    v1.addWidget(gb_sl)

    gb_b = QGroupBox(t('研究字节'))
    hb = QHBoxLayout(gb_b)
    hb.setContentsMargins(12, 14, 12, 8)
    byte_en = QCheckBox(t('锁定研究字节为：'))
    byte_val = QLineEdit('999999')
    byte_val.setFixedWidth(130)
    hb.addWidget(byte_en)
    hb.addWidget(byte_val)
    hb.addWidget(QLabel(t('（低于此数会自动补满）')))
    hb.addStretch(1)
    v1.addWidget(gb_b)
    v1.addStretch(1)
    tabs.addTab(tab1, t('作弊'))

    # ============================================================ Tab 强化（v2.3）
    tabB = QWidget()
    vB = QVBoxLayout(tabB)
    vB.setContentsMargins(10, 10, 10, 10)
    vB.setSpacing(8)

    gb_mach = QGroupBox(t('生产 / 研究加速'))
    vm = QGridLayout(gb_mach)
    vm.setContentsMargins(12, 14, 12, 10)
    vm.setHorizontalSpacing(10)
    vm.setVerticalSpacing(6)
    cb_machine = QCheckBox(t('生产机器免电 + 秒完成（熔炉 / 化学实验室 / 大气冷凝器 / 土壤离心机 / 研究仓）'))
    vm.addWidget(cb_machine, 0, 0, 1, 4)
    boost_sl = {}     # key -> (启用cb, 滑块, 数值label, div, nd)

    def add_boost_slider(row, key, label, default):
        vm.addWidget(QLabel(label), row, 0)
        sl = QSlider(Qt.Horizontal)
        sl.setRange(1, 20)
        sl.setValue(default)
        sl.setFixedWidth(180)
        vm.addWidget(sl, row, 1)
        vl = QLabel('%d×' % default)
        vl.setFixedWidth(50)
        vm.addWidget(vl, row, 2)
        en = QCheckBox(t('启用'))
        vm.addWidget(en, row, 3)
        boost_sl[key] = (en, sl, vl, 1, 0)

    add_boost_slider(1, 'research_rate', t('研究速度倍率'), 10)
    vB.addWidget(gb_mach)

    gb_pow = QGroupBox(t('电力强化'))
    vpw = QGridLayout(gb_pow)
    vpw.setContentsMargins(12, 14, 12, 10)
    vpw.setHorizontalSpacing(10)
    vpw.setVerticalSpacing(6)
    vpw.addWidget(QLabel(t('太阳光强度倍率')), 0, 0)
    sl_solar = QSlider(Qt.Horizontal)
    sl_solar.setRange(1, 20)
    sl_solar.setValue(5)
    sl_solar.setFixedWidth(180)
    vpw.addWidget(sl_solar, 0, 1)
    vl_solar = QLabel('5×')
    vl_solar.setFixedWidth(50)
    vpw.addWidget(vl_solar, 0, 2)
    en_solar = QCheckBox(t('启用'))
    vpw.addWidget(en_solar, 0, 3)
    boost_sl['solar_mult'] = (en_solar, sl_solar, vl_solar, 1, 0)
    cb_wind = QCheckBox(t('风力强制最大（风力机满功率运转，发电输出 ×20）'))
    vpw.addWidget(cb_wind, 1, 0, 1, 4)
    vB.addWidget(gb_pow)

    gb_jet = QGroupBox(t('创造模式 / 喷气背包'))
    vjt = QGridLayout(gb_jet)
    vjt.setContentsMargins(12, 14, 12, 10)
    vjt.setHorizontalSpacing(10)
    vjt.setVerticalSpacing(6)
    cb_creative = QCheckBox(t('创造模式总开关（免费氧气/燃料、无敌、无限背包电、全部物品已解锁、无视危险）'))
    vjt.addWidget(cb_creative, 0, 0, 1, 4)
    vjt.addWidget(QLabel(t('喷气背包推力倍率')), 1, 0)
    sl_jet = QSlider(Qt.Horizontal)
    sl_jet.setRange(1, 20)
    sl_jet.setValue(3)
    sl_jet.setFixedWidth(180)
    vjt.addWidget(sl_jet, 1, 1)
    vl_jet = QLabel('3×')
    vl_jet.setFixedWidth(50)
    vjt.addWidget(vl_jet, 1, 2)
    en_jet = QCheckBox(t('启用'))
    vjt.addWidget(en_jet, 1, 3)
    boost_sl['jet_thrust'] = (en_jet, sl_jet, vl_jet, 1, 0)
    vjt.addWidget(QLabel(t('载具速度倍率（探测车 / 穿梭机 / 挂车）')), 2, 0)
    sl_veh = QSlider(Qt.Horizontal)
    sl_veh.setRange(1, 20)
    sl_veh.setValue(3)
    sl_veh.setFixedWidth(180)
    vjt.addWidget(sl_veh, 2, 1)
    vl_veh = QLabel('3×')
    vl_veh.setFixedWidth(50)
    vjt.addWidget(vl_veh, 2, 2)
    en_veh = QCheckBox(t('启用'))
    vjt.addWidget(en_veh, 2, 3)
    boost_sl['veh_speed'] = (en_veh, sl_veh, vl_veh, 1, 0)
    vB.addWidget(gb_jet)

    tipB = QLabel(t('说明：① 机器秒完成 = 熔炉/化学实验室 不耗电 + 生产时间 0.02 秒；大气冷凝器 产气速度 ×500；'
                  '土壤离心机 消耗/出料时间 0.02 秒；研究仓 研究速度 ×50。\n'
                  '② 太阳光强度倍率直接放大太阳能板输出功率（实测 ×20 时 4 → 80）；风力强制最大把风力机输出固定为 ×20。\n'
                  '③ 喷气背包推力倍率同时放大喷气背包 / 跳跃推进器的推力与速度上限（最高 ×20）。\n'
                  '④ 载具速度倍率把探测车 / 穿梭机 / 挂车 的 MaxSpeed（默认 2400）×倍率（最高 ×20）。\n'
                  '⑤ 创造模式总开关会同时打开：创造模式、全目录解锁、免费氧气、免费燃料、无视危险、无敌、无限背包电力；'
                  '取消勾选会逐一还原成原来的值。'))
    tipB.setWordWrap(True)
    tipB.setObjectName('hint')
    vB.addWidget(tipB)
    vB.addStretch(1)
    tabs.addTab(tabB, t('强化'))

    # ============================================================ Tab 2 刷物品
    tab2 = QWidget()
    v2 = QVBoxLayout(tab2)
    v2.setContentsMargins(10, 10, 10, 10)
    v2.setSpacing(8)
    gb_sp = QGroupBox(t('刷物品（直接生成在角色面前）'))
    vs = QVBoxLayout(gb_sp)
    vs.setContentsMargins(12, 14, 12, 8)
    vs.setSpacing(8)

    r1 = QHBoxLayout()
    r1.addWidget(QLabel(t('分类：')))
    cat_box = I18nComboBox()
    cat_box.addItems(['全部'] + list(sp.CATALOG.keys()))
    cat_box.setFixedWidth(150)
    r1.addWidget(cat_box)
    r1.addWidget(QLabel(t('物品：')))
    item_box = I18nComboBox()
    item_box.setFixedWidth(230)
    r1.addWidget(item_box)
    btn_fav = QPushButton(t('☆ 收藏'))
    btn_fav.setObjectName('gray')
    btn_fav.setFixedWidth(92)
    r1.addWidget(btn_fav)
    r1.addStretch(1)
    vs.addLayout(r1)

    item_map = {}
    for cat, items in sp.CATALOG.items():
        for name, cls in items:
            item_map[name] = cls
    all_names = [n for items in sp.CATALOG.values() for n, _ in items]
    item_cls_names = {name: cls for cat, items in sp.CATALOG.items() for name, cls in items}

    def refresh_items(*_):
        c = cat_box.currentText()
        names = all_names if c == '全部' else [n for n, _ in sp.CATALOG[c]]
        item_box.blockSignals(True)
        item_box.clear()
        item_box.addItems(names)
        if '便携式制氧机' in names:
            item_box.setCurrentText('便携式制氧机')
        item_box.blockSignals(False)
        try:
            sync_fav_btn()
        except Exception:
            pass
    cat_box.currentIndexChanged.connect(refresh_items)
    refresh_items()

    # ---------- 收藏夹（v2.3） ----------
    favs = _load_json(CFG_FAV, [])
    if not isinstance(favs, list):
        favs = []
    favs = [n for n in favs if n in item_map]

    r0 = QHBoxLayout()
    r0.addWidget(QLabel(t('收藏夹：')))
    fav_box = I18nComboBox()
    fav_box.setFixedWidth(230)
    r0.addWidget(fav_box)
    btn_fav_gen = QPushButton(t('生成收藏'))
    btn_fav_gen.setObjectName('gray')
    r0.addWidget(btn_fav_gen)
    btn_fav_del = QPushButton(t('移除收藏'))
    btn_fav_del.setObjectName('gray')
    r0.addWidget(btn_fav_del)
    r0.addStretch(1)
    vs.addLayout(r0)

    def refresh_favs():
        fav_box.blockSignals(True)
        fav_box.clear()
        fav_box.addItems(favs if favs else ['（还没有收藏）'])
        fav_box.blockSignals(False)
        try:
            sync_fav_btn()
        except Exception:
            pass

    def sync_fav_btn():
        cur = item_box.currentText()
        btn_fav.setText(t('★ 已收藏') if cur in favs else t('☆ 收藏'))

    def toggle_fav():
        cur = item_box.currentText()
        if cur not in item_map:
            return
        if cur in favs:
            favs.remove(cur)
            spawn_res_lbl.setText(t('已取消收藏「%s」') % cur)
        else:
            favs.append(cur)
            spawn_res_lbl.setText(t('★ 已收藏「%s」（保存在收藏夹下拉里）') % cur)
        _save_json(CFG_FAV, favs)
        refresh_favs()

    btn_fav.clicked.connect(toggle_fav)
    item_box.currentTextChanged.connect(lambda *_: sync_fav_btn())

    def fav_select(*_):
        nm = fav_box.currentText()
        if nm in item_map:
            cat_box.blockSignals(True)
            cat_box.setCurrentText('全部')
            cat_box.blockSignals(False)
            refresh_items()
            item_box.setCurrentText(nm)

    fav_box.currentIndexChanged.connect(fav_select)

    def fav_gen():
        nm = fav_box.currentText()
        if nm in item_map:
            worker.spawn_q.put((nm, item_map[nm], int(cnt_spin.value()), bool(pkg_cb.isChecked()), bool(cb_near.isChecked())))
            spawn_res_lbl.setText(t('正在生成「%s」…') % nm)

    btn_fav_gen.clicked.connect(fav_gen)

    def fav_del():
        nm = fav_box.currentText()
        if nm in favs:
            favs.remove(nm)
            _save_json(CFG_FAV, favs)
            refresh_favs()
            spawn_res_lbl.setText(t('已移除收藏「%s」') % nm)

    btn_fav_del.clicked.connect(fav_del)
    refresh_favs()

    r2 = QHBoxLayout()
    r2.addWidget(QLabel(t('数量：')))
    cnt_spin = QSpinBox()
    cnt_spin.setRange(1, 50)
    cnt_spin.setValue(1)
    cnt_spin.setFixedWidth(60)
    r2.addWidget(cnt_spin)
    pkg_cb = QCheckBox(t('打包成箱'))
    r2.addWidget(pkg_cb)
    cb_near = QCheckBox(t('生成在脚边（按 E 直接捡进背包/载具）'))
    r2.addWidget(cb_near)
    r2.addSpacing(10)
    btn_spawn = QPushButton(t('★ 生成物品'))
    r2.addWidget(btn_spawn)
    r2.addStretch(1)
    vs.addLayout(r2)

    spawn_res_lbl = QLabel('')
    spawn_res_lbl.setStyleSheet('color:#fbbf24;')
    vs.addWidget(spawn_res_lbl)

    r3 = QHBoxLayout()
    r3.addWidget(QLabel(t('快捷生成：')))
    quick_btns = []
    for qname, qcls in [(t('系绳'), 'TetherBundle_C'), (t('制氧机'), 'Oxygenator_T1_C'),
                        (t('肼燃料'), 'Fuel_C'), (t('化合物'), 'Compound_C')]:
        b = QPushButton(qname)
        b.setObjectName('gray')
        r3.addWidget(b)
        quick_btns.append((b, qname, qcls))
    r3.addStretch(1)
    vs.addLayout(r3)

    r4 = QHBoxLayout()
    r4.addWidget(QLabel(t('载具快捷：')))
    for qname, qcls in [(t('拖拉机'), 'RoverT2_C'), (t('大型探测车'), 'Rover_XL_C'),
                        (t('大型穿梭机'), 'Shuttle_Large_C'), (t('悬浮滑板'), 'Hoverboard_IT_C')]:
        b = QPushButton(qname)
        b.setObjectName('gray')
        r4.addWidget(b)
        quick_btns.append((b, qname, qcls))
    r4.addStretch(1)
    vs.addLayout(r4)
    v2.addWidget(gb_sp)
    v2.addStretch(1)
    tabs.addTab(tab2, t('刷物品'))

    # ============================================================ Tab 3 工具
    tab3 = QWidget()
    v3 = QVBoxLayout(tab3)
    v3.setContentsMargins(10, 10, 10, 10)
    v3.setSpacing(8)

    gb_pos = QGroupBox(t('传送 / 保存点'))
    hp = QHBoxLayout(gb_pos)
    hp.setContentsMargins(12, 14, 12, 10)
    hp.setSpacing(8)
    btn_savepos = QPushButton(t('保存位置'))
    btn_savepos.setObjectName('gray')
    btn_tp = QPushButton(t('传送回去'))
    btn_flyup = QPushButton(t('向上飞 30 米'))
    btn_gohome = QPushButton(t('🏠 回基地'))
    btn_tpback = QPushButton(t('↩ 回到传送前'))
    btn_tpback.setObjectName('gray')
    hp.addWidget(btn_savepos)
    hp.addWidget(btn_tp)
    hp.addWidget(btn_flyup)
    hp.addWidget(btn_gohome)
    hp.addWidget(btn_tpback)
    hp.addStretch(1)
    v3.addWidget(gb_pos)

    # ---------- 多坐标书签（v2.3） ----------
    gb_bm = QGroupBox(t('多坐标书签（可存多个地点，双击书签直接传送）'))
    vb = QVBoxLayout(gb_bm)
    vb.setContentsMargins(12, 14, 12, 8)
    vb.setSpacing(6)
    bm_list = QListWidget()
    bm_list.setFixedHeight(92)
    vb.addWidget(bm_list)
    hbm = QHBoxLayout()
    bm_name = QLineEdit()
    bm_name.setPlaceholderText(t('书签名称（留空自动编号）'))
    bm_name.setFixedWidth(190)
    hbm.addWidget(bm_name)
    btn_bm_add = QPushButton(t('＋ 记录当前位置'))
    btn_bm_tp = QPushButton(t('➜ 传送到所选'))
    btn_bm_del = QPushButton(t('✕ 删除所选'))
    btn_bm_del.setObjectName('gray')
    hbm.addWidget(btn_bm_add)
    hbm.addWidget(btn_bm_tp)
    hbm.addWidget(btn_bm_del)
    hbm.addStretch(1)
    vb.addLayout(hbm)
    v3.addWidget(gb_bm)

    bms = _load_json(CFG_BM, [])
    if not isinstance(bms, list):
        bms = []

    def refresh_bm():
        bm_list.clear()
        for i, b in enumerate(bms):
            try:
                bm_list.addItem('%d. %s   (%.0f, %.0f, %.0f)' % (i + 1, b.get('name', t('书签')),
                                                               float(b['x']), float(b['y']), float(b['z'])))
            except Exception:
                pass

    refresh_bm()

    def bm_tp_selected(*_):
        i = bm_list.currentRow()
        if i < 0 or i >= len(bms):
            tool_lbl.setText(t('✘ 请先在列表里选中一个书签'))
            return
        b = bms[i]
        worker.req_q.put(('setpos', float(b['x']), float(b['y']), float(b['z'])))
        tool_lbl.setText(t('传送中…'))

    bm_list.itemDoubleClicked.connect(bm_tp_selected)
    btn_bm_tp.clicked.connect(bm_tp_selected)
    btn_bm_add.clicked.connect(lambda: (worker.req_q.put(('addbm', bm_name.text().strip())), tool_lbl.setText(t('记录坐标中…'))))

    def bm_del_selected():
        i = bm_list.currentRow()
        if 0 <= i < len(bms):
            nm = bms.pop(i).get('name', '')
            _save_json(CFG_BM, bms)
            refresh_bm()
            tool_lbl.setText(t('已删除书签「%s」') % nm)

    btn_bm_del.clicked.connect(bm_del_selected)

    gb_xyz = QGroupBox(t('自定义坐标传送（单位：厘米，1 米 = 100）'))
    hx = QHBoxLayout(gb_xyz)
    hx.setContentsMargins(12, 14, 12, 8)
    ed_x = QLineEdit(); ed_x.setFixedWidth(105)
    ed_y = QLineEdit(); ed_y.setFixedWidth(105)
    ed_z = QLineEdit(); ed_z.setFixedWidth(105)
    for ed in (ed_x, ed_y, ed_z):
        ed.setPlaceholderText('0')
    hx.addWidget(QLabel('X')); hx.addWidget(ed_x)
    hx.addWidget(QLabel('Y')); hx.addWidget(ed_y)
    hx.addWidget(QLabel('Z')); hx.addWidget(ed_z)
    btn_getpos = QPushButton(t('读取当前'))
    btn_getpos.setObjectName('gray')
    btn_goto = QPushButton(t('传送过去'))
    hx.addWidget(btn_getpos)
    hx.addWidget(btn_goto)
    hx.addStretch(1)
    v3.addWidget(gb_xyz)

    gb_res = QGroupBox(t('资源 / 存档备份 / 状态 HUD'))
    vr3 = QVBoxLayout(gb_res)
    vr3.setContentsMargins(12, 14, 12, 10)
    vr3.setSpacing(8)
    hr = QHBoxLayout()
    hr.setSpacing(8)
    btn_topup = QPushButton(t('一键补满资源'))
    btn_topup.setObjectName('gray')
    btn_vacuum = QPushButton(t('🧲 吸取附近'))
    vac_radius = QSpinBox()
    vac_radius.setRange(5, 200)
    vac_radius.setValue(30)
    vac_radius.setFixedWidth(78)
    vac_radius.setSuffix(t(' 米'))
    vac_mode = QComboBox()
    for _vn, _vk in ((t('资源矿'), 'resource'), (t('研究物'), 'research'), (t('尸体/背包'), 'corpse'), (t('全部'), 'all')):
        vac_mode.addItem(_vn, _vk)
    vac_mode.setFixedWidth(104)
    btn_soil = QPushButton(t('土壤拉满'))
    btn_soil.setObjectName('gray')
    hr.addWidget(btn_topup)
    hr.addWidget(btn_vacuum)
    hr.addWidget(vac_mode)
    hr.addWidget(vac_radius)
    hr.addWidget(btn_soil)
    hr.addStretch(1)
    vr3.addLayout(hr)
    hr2 = QHBoxLayout()
    hr2.setSpacing(8)
    btn_backup = QPushButton(t('💾 一键备份当前存档到桌面'))
    btn_backup.setObjectName('gray')
    cb_autobak = QCheckBox(t('存档变化时自动备份到桌面'))
    cb_hud = QCheckBox(t('显示状态 HUD（坐标 / 高度 / 速度 / 氧气 / 电量 / 生命）'))
    hr2.addWidget(btn_backup)
    hr2.addWidget(cb_autobak)
    hr2.addSpacing(6)
    hr2.addWidget(cb_hud)
    hr2.addStretch(1)
    vr3.addLayout(hr2)
    v3.addWidget(gb_res)

    gb_mis = QGroupBox(t('任务 / 背包（v2.6 新增）'))
    vmis = QVBoxLayout(gb_mis)
    vmis.setContentsMargins(12, 14, 12, 8)
    vmis.setSpacing(6)
    hmi = QHBoxLayout()
    hmi.setSpacing(8)
    btn_mission_st = QPushButton(t('查看任务状态'))
    btn_mission_st.setObjectName('gray')
    btn_missions = QPushButton(t('🏁 一键完成全部任务'))
    mis_lbl = QLabel(t('把当前所有活跃任务按正常流程完成（发奖励 / 解锁后续任务）'))
    mis_lbl.setObjectName('hint')
    hmi.addWidget(btn_mission_st)
    hmi.addWidget(btn_missions)
    hmi.addWidget(mis_lbl, 1)
    vmis.addLayout(hmi)
    hbg = QHBoxLayout()
    hbg.setSpacing(8)
    btn_bag_st = QPushButton(t('查看背包'))
    btn_bag_st.setObjectName('gray')
    btn_bag_drop = QPushButton(t('🎒 清空背包（丢到脚边）'))
    btn_bag_wipe = QPushButton(t('清空背包（直接销毁）'))
    btn_bag_wipe.setObjectName('gray')
    hbg.addWidget(btn_bag_st)
    hbg.addWidget(btn_bag_drop)
    hbg.addWidget(btn_bag_wipe)
    hbg.addStretch(1)
    vmis.addLayout(hbg)
    v3.addWidget(gb_mis)

    tool_lbl = QLabel('')
    tool_lbl.setObjectName('msg')
    tool_lbl.setWordWrap(True)
    v3.addWidget(tool_lbl)

    tip3 = QLabel(t('· 回基地 = 传到最近庇护所旁边的室外空地并自动落地（v2.6 修复：不再钻进建筑）；坐在座位/载具里先按 E 起身。\n'
                  '· 吸取附近 = 把半径内散落的 资源矿 / 研究物 / 尸体·背包 / 全部（v2.6 新增下拉筛选）搬到脚前，走近按 E 捡起。\n'
                  '· 任务 / 背包（v2.6）= 一键完成全部活跃任务（游戏自带流程）；清空背包资源格（丢到脚边 / 直接销毁）。\n'
                  '· 自由飞行（v2.6 全向）= W/S 沿镜头方向前进后退、A/D 平移、空格升 / Ctrl 降、松开悬停；速度 = 800 ×「超级速度」倍率；'
                  '关掉飞行会自动落地保护，落地后自动还原。\n'
                  '· 土壤拉满 = 把变形枪土壤储量填到上限。热键在「设置」里自定义；传送后都可点「↩ 回到传送前」撤回。\n'
                  '· 「一键备份当前存档到桌面」只新建不覆盖；勾「自动备份」后存档一保存就会自动复制一份。'))
    tip3.setWordWrap(True)
    tip3.setObjectName('hint')
    v3.addWidget(tip3)
    v3.addStretch(1)
    tabs.addTab(tab3, t('工具'))

    # ============================================================ Tab 4 雷达
    tab4 = QWidget()
    v4 = QVBoxLayout(tab4)
    v4.setContentsMargins(10, 10, 10, 10)
    v4.setSpacing(10)

    gb_rd = QGroupBox(t('雷达 ESP（全屏透明叠加层）'))
    vr = QVBoxLayout(gb_rd)
    vr.setContentsMargins(12, 14, 12, 8)
    vr.setSpacing(8)
    cb_radar = QCheckBox(t('开启雷达（在游戏画面上叠加显示物品位置）'))
    cb_radar.setStyleSheet('font-weight:bold; color:#93c5fd;')
    vr.addWidget(cb_radar)
    rowc = QHBoxLayout()
    cb_res = QCheckBox(t('资源矿（绿）'))
    cb_research = QCheckBox(t('研究物（青）'))
    cb_corpse = QCheckBox(t('尸体 / 背包（橙）'))
    for c in (cb_res, cb_research, cb_corpse):
        c.setChecked(True)
        rowc.addWidget(c)
    rowc.addStretch(1)
    vr.addLayout(rowc)
    rowc2 = QHBoxLayout()
    cb_vehicle = QCheckBox(t('载具（粉）'))
    cb_station = QCheckBox(t('研究仓（黄）'))
    cb_beacon = QCheckBox(t('信标（红）'))
    for c in (cb_vehicle, cb_station, cb_beacon):
        c.setChecked(True)
        rowc2.addWidget(c)
    rowc2.addStretch(1)
    vr.addLayout(rowc2)
    rowf = QHBoxLayout()
    cb_resfilter = QCheckBox(t('只找指定资源：'))
    resfilter_box = I18nComboBox()
    resfilter_box.addItems([n.strip() for n, _ in sp.CATALOG['资源 / 精炼物']])
    resfilter_box.setFixedWidth(190)
    resfilter_box.setEnabled(False)
    rowf.addWidget(cb_resfilter)
    rowf.addWidget(resfilter_box)
    rowf.addStretch(1)
    vr.addLayout(rowf)
    rowd = QHBoxLayout()
    rowd.addWidget(QLabel(t('最远显示距离：')))
    dist_spin = QSpinBox()
    dist_spin.setRange(50, 5000)
    dist_spin.setValue(1500)
    dist_spin.setSingleStep(100)
    dist_spin.setFixedWidth(80)
    rowd.addWidget(dist_spin)
    rowd.addWidget(QLabel(t('米')))
    rowd.addStretch(1)
    vr.addLayout(rowd)
    v4.addWidget(gb_rd)

    gb_tgt = QGroupBox(t('雷达目标（开启雷达后实时刷新，双击直接传送过去）'))
    vt = QVBoxLayout(gb_tgt)
    vt.setContentsMargins(12, 14, 12, 10)
    vt.setSpacing(6)
    radar_list = QListWidget()
    radar_list.setFixedHeight(150)
    radar_list.addItem(t('（开启雷达后这里会显示最近的目标）'))
    vt.addWidget(radar_list)
    ht = QHBoxLayout()
    ht.setSpacing(8)
    btn_tgt_tp = QPushButton(t('➜ 传送到所选目标'))
    ht.addWidget(btn_tgt_tp)
    ht.addStretch(1)
    vt.addLayout(ht)
    v4.addWidget(gb_tgt)

    tip4 = QLabel(t('说明：开启后屏幕会叠加半透明指引线 + 圆点 + 名称 + 距离（资源用真实名称，如 石墨 / 石英）；屏幕右侧还有「最近目标」侧栏列表（最近 12 个，按距离排序）。\n'
                  '屏幕内物品直接连线到准星；屏幕外/身后的物品在屏幕边缘用彩色圆点 + 小箭头提示方向（每个方向只显示最近的一个）。\n'
                  '类别：资源矿(绿) / 研究物(青) / 尸体·背包(橙) / 载具(粉) / 研究仓(黄) / 信标(红)。勾「只找指定资源」后，资源类只显示所选的那种（其它类别照常）。\n'
                  '上方列表和画面里的目标对应，双击其中一行（或选中后点按钮）就能直接传送过去；默认显示 1500 米内最近 60 个目标，关闭雷达即隐藏叠加层并停止采样。'))
    tip4.setWordWrap(True)
    tip4.setObjectName('hint')
    v4.addWidget(tip4)
    v4.addStretch(1)
    tabs.addTab(tab4, t('雷达'))

    # ============================================================ Tab 5 设置（v2.4）
    HK_ACTIONS = [
        ('god', t('切换 无敌')), ('oxygen', t('切换 无限氧气')), ('power', t('切换 无限能量')),
        ('craft', t('切换 背包免费秒造')), ('worldprint', t('切换 全部打印机')), ('jetpack', t('切换 无限燃料')),
        ('savepos', t('保存位置')), ('tp', t('传送回保存点')), ('flyup', t('向上飞 30 米')),
        ('gohome', t('一键回基地')), ('vacuum', t('吸取附近资源')), ('togglewin', t('显示/隐藏本窗口')),
    ]
    HK_DEFAULT = {'god': 'Alt+1', 'oxygen': 'Alt+2', 'power': 'Alt+3', 'craft': 'Alt+4',
                  'worldprint': 'Alt+5', 'jetpack': 'Alt+6', 'savepos': 'Alt+7', 'tp': 'Alt+8',
                  'flyup': 'Alt+9', 'gohome': 'Alt+G', 'vacuum': 'Alt+V', 'togglewin': 'Alt+0'}
    cfg0 = _load_json(CFG_STATE, {})
    if not isinstance(cfg0, dict):
        cfg0 = {}
    hk_cfg = dict(HK_DEFAULT)
    if isinstance(cfg0.get('hotkeys'), dict):
        for k2, v2 in cfg0['hotkeys'].items():
            if k2 in hk_cfg and isinstance(v2, str):
                hk_cfg[k2] = v2

    tab5 = QWidget()
    v5 = QVBoxLayout(tab5)
    v5.setContentsMargins(10, 10, 10, 10)
    v5.setSpacing(8)

    gb_hk = QGroupBox(t('自定义热键（点输入框后按下新的组合键；清空 = 不注册）'))
    vhk = QVBoxLayout(gb_hk)
    vhk.setContentsMargins(12, 14, 12, 10)
    vhk.setSpacing(6)
    kh_grid = QGridLayout()
    kh_grid.setHorizontalSpacing(14)
    kh_grid.setVerticalSpacing(5)
    hk_edits = {}
    for i2, (act, label) in enumerate(HK_ACTIONS):
        col = (i2 // 6) * 3
        row = i2 % 6
        kh_grid.addWidget(QLabel(label), row, col)
        ed = QKeySequenceEdit(QKeySequence(hk_cfg.get(act, '')))
        ed.setFixedWidth(125)
        hk_edits[act] = ed
        kh_grid.addWidget(ed, row, col + 1)
    vhk.addLayout(kh_grid)
    hhk = QHBoxLayout()
    hhk.setSpacing(8)
    btn_hk_apply = QPushButton(t('✓ 应用热键'))
    btn_hk_def = QPushButton(t('恢复默认热键'))
    btn_hk_def.setObjectName('gray')
    hhk.addWidget(btn_hk_apply)
    hhk.addWidget(btn_hk_def)
    hhk.addStretch(1)
    vhk.addLayout(hhk)
    v5.addWidget(gb_hk)

    gb_cfg = QGroupBox(t('其它'))
    vc = QVBoxLayout(gb_cfg)
    vc.setContentsMargins(12, 14, 12, 10)
    vc.setSpacing(6)
    cb_remember = QCheckBox(t('记住上次的勾选 / 滑块 / 热键 / 自动备份开关（保存到同目录 astro_config.json，下次打开自动恢复）'))
    cb_remember.setChecked(True)
    vc.addWidget(cb_remember)
    tip5 = QLabel(t('提示：热键是全局的（游戏在前台也能按）；如果某个组合键被其它软件占用会注册失败，换一个即可。'))
    tip5.setWordWrap(True)
    tip5.setObjectName('hint')
    vc.addWidget(tip5)
    v5.addWidget(gb_cfg)
    v5.addStretch(1)
    tabs.addTab(tab5, t('设置'))

    # ---------- 底部 ----------
    bot = QHBoxLayout()
    bot.setSpacing(8)
    btn_preset = QPushButton(t('⚡ 一键轻松预设'))
    btn_preset.setObjectName('hero')
    btn_restore = QPushButton(t('全部还原（关闭所有修改）'))
    btn_restore.setObjectName('gray')
    btn_quit = QPushButton(t('退出'))
    btn_quit.setObjectName('gray')
    bot.addWidget(btn_preset)
    bot.addWidget(btn_restore)
    bot.addStretch(1)
    bot.addWidget(btn_quit)
    lay.addLayout(bot)

    # ---------- 逻辑 ----------
    def sync_opt(*_):
        opt = {}
        for k, cb in sw_vars.items():
            if cb.isChecked():
                opt[k] = True
        for key, (en, sl, vl, div, nd) in slider_widgets.items():
            v = sl.value() / div
            vl.setText('%.*f' % (nd, v))
            if en.isChecked():
                opt[key] = float(v)
        for key, (en, sl, vl, div, nd) in boost_sl.items():
            v = sl.value() / div
            vl.setText('%d×' % int(round(v)))
            if en.isChecked():
                opt[key] = float(v)
        for key, cb in (('machine', cb_machine), ('wind_max', cb_wind), ('creative_all', cb_creative)):
            if cb.isChecked():
                opt[key] = True
        with worker.lock:
            worker.opt = opt
            bv = None
            if byte_en.isChecked():
                try:
                    bv = int(float(byte_val.text().strip() or '0'))
                    if bv > 0:
                        byte_val.setText(str(bv))
                except Exception:
                    bv = None
            worker.bytes_val = bv

    for cb in sw_vars.values():
        cb.stateChanged.connect(sync_opt)
    for key, (en, sl, vl, div, nd) in slider_widgets.items():
        en.stateChanged.connect(sync_opt)
        sl.valueChanged.connect(sync_opt)
    for key, (en, sl, vl, div, nd) in boost_sl.items():
        en.stateChanged.connect(sync_opt)
        sl.valueChanged.connect(sync_opt)
    for cb in (cb_machine, cb_wind, cb_creative):
        cb.stateChanged.connect(sync_opt)
    byte_en.stateChanged.connect(sync_opt)
    byte_val.textChanged.connect(sync_opt)

    def apply_preset():
        """一键轻松预设：一套平衡的爽玩配置（创造模式/永久白天/游戏加速不开启，需要可自己再勾）。"""
        preset_sw = ['god', 'oxygen', 'power', 'nofall', 'craft', 'worldprint', 'jetpack',
                     'hardness', 'storm', 'autofill', 'unlock']
        for k, cb in sw_vars.items():
            cb.blockSignals(True)
            cb.setChecked(k in preset_sw)
            cb.blockSignals(False)
        preset_sl = {'jump': 3.0, 'speed': 2.0, 'light': 2.0, 'terrain': 2.0, 'range': 2.0}
        for key, (en, sl, vl, div, nd) in slider_widgets.items():
            en.blockSignals(True)
            if key in preset_sl:
                en.setChecked(True)
                sl.blockSignals(True)
                sl.setValue(int(round(preset_sl[key] * div)))
                sl.blockSignals(False)
            else:
                en.setChecked(False)
            en.blockSignals(False)
        for key, val in (('research_rate', 10), ('solar_mult', 5), ('jet_thrust', 3)):
            en, sl, vl, div, nd = boost_sl[key]
            en.blockSignals(True)
            en.setChecked(True)
            sl.blockSignals(True)
            sl.setValue(val)
            sl.blockSignals(False)
            en.blockSignals(False)
        en_v, sl_v, vl_v, _dv, _ndv = boost_sl['veh_speed']
        en_v.blockSignals(True)
        en_v.setChecked(False)
        sl_v.blockSignals(True)
        sl_v.setValue(3)
        sl_v.blockSignals(False)
        en_v.blockSignals(False)
        for cb, on in ((cb_machine, True), (cb_wind, True), (cb_creative, False)):
            cb.blockSignals(True)
            cb.setChecked(on)
            cb.blockSignals(False)
        byte_en.blockSignals(True)
        byte_en.setChecked(False)
        byte_en.blockSignals(False)
        sync_opt()
        tool_lbl.setText(t('✔ 已应用「轻松预设」：无敌/无限氧/无限电/无摔伤/背包免费秒造/全打印机/无限燃料/无视硬度/关风暴/自动回填/解锁图纸 '
                         '+ 超级跳3× / 移速2× / 灯光2× / 挖掘2× / 范围2× + 机器秒完成 / 研究10× / 太阳能5× / 风力最大 / 喷气推力3×'))

    btn_preset.clicked.connect(apply_preset)

    def do_spawn():
        name = item_box.currentText()
        if name not in item_map:
            QMessageBox.information(win, t('提示'), t('请先在下拉框里选择一个物品'))
            return
        worker.spawn_q.put((name, item_map[name], int(cnt_spin.value()), bool(pkg_cb.isChecked()), bool(cb_near.isChecked())))
        spawn_res_lbl.setText(t('正在生成「%s」…') % name)

    btn_spawn.clicked.connect(do_spawn)

    def do_quick(qname, qcls):
        worker.spawn_q.put((qname, qcls, 1, False, False))
        spawn_res_lbl.setText(t('正在生成「%s」…') % qname)

    for b, qname, qcls in quick_btns:
        b.clicked.connect(lambda _=False, n=qname, c=qcls: do_quick(n, c))

    btn_savepos.clicked.connect(lambda: (worker.req_q.put('savepos'), tool_lbl.setText(t('读取坐标中…'))))
    btn_tp.clicked.connect(lambda: (worker.req_q.put('tp'), tool_lbl.setText(t('传送中…'))))
    btn_flyup.clicked.connect(lambda: (worker.req_q.put('flyup'), tool_lbl.setText(t('上升中…'))))
    btn_tpback.clicked.connect(lambda: (worker.req_q.put('tpback'), tool_lbl.setText(t('传送中…'))))
    btn_topup.clicked.connect(lambda: (worker.req_q.put('topup'), tool_lbl.setText(t('补满中…'))))
    btn_getpos.clicked.connect(lambda: (worker.req_q.put('getpos'), tool_lbl.setText(t('读取坐标中…'))))
    btn_gohome.clicked.connect(lambda: (worker.req_q.put('gohome'), tool_lbl.setText(t('正在找最近的庇护所…'))))
    btn_vacuum.clicked.connect(lambda: (worker.req_q.put(('vacuum', float(vac_radius.value()), vac_mode.currentData())),
                                        tool_lbl.setText(t('正在吸取附近（%s）…') % vac_mode.currentText())))
    btn_mission_st.clicked.connect(lambda: (worker.req_q.put('mission_status'), tool_lbl.setText(t('正在读取任务状态…'))))
    btn_missions.clicked.connect(lambda: (worker.req_q.put('missions'), tool_lbl.setText(t('正在逐个完成任务…（任务多时需要十几秒，请稍等）'))))
    btn_bag_st.clicked.connect(lambda: (worker.req_q.put('bag_status'), tool_lbl.setText(t('正在读取背包…'))))
    btn_bag_drop.clicked.connect(lambda: (worker.req_q.put(('bag_clear', 'drop')), tool_lbl.setText(t('正在清空背包（丢到脚边）…'))))

    def _bag_wipe():
        r = QMessageBox.question(win, t('确认销毁'), t('直接销毁背包里的物品（不可恢复）？\n只想清出来可以点「丢到脚边」。'),
                                 QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if r == QMessageBox.Yes:
            worker.req_q.put(('bag_clear', 'wipe'))
            tool_lbl.setText(t('正在销毁背包物品…'))
    btn_bag_wipe.clicked.connect(_bag_wipe)
    btn_soil.clicked.connect(lambda: (worker.req_q.put('soil'), tool_lbl.setText(t('正在拉满土壤…'))))

    def do_backup(silent=False):
        """一键备份当前存档（整个 SaveGames 目录）到桌面新文件夹；不覆盖、不触碰任何已有备份。"""
        src = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Astro', 'Saved', 'SaveGames')
        if not os.path.isdir(src):
            if not silent:
                tool_lbl.setText(t('✘ 没找到存档目录：') + src)
            return
        desktop = os.path.join(os.environ.get('USERPROFILE', ''), 'Desktop')
        if not os.path.isdir(desktop):
            try:
                buf = ctypes.create_unicode_buffer(260)
                ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf)
                desktop = buf.value
            except Exception:
                pass
        if not os.path.isdir(desktop):
            tool_lbl.setText(t('✘ 找不到桌面目录'))
            return
        stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        dst = os.path.join(desktop, t('Astroneer_存档备份_') + stamp)
        k = 2
        while os.path.exists(dst):
            dst = os.path.join(desktop, t('Astroneer_存档备份_%s_%d') % (stamp, k))
            k += 1
        n = 0
        size = 0
        nfail = 0
        try:
            os.makedirs(dst, exist_ok=False)
            for r0, ds, fs in os.walk(src):
                rel = os.path.relpath(r0, src)
                tdir = dst if rel == '.' else os.path.join(dst, rel)
                os.makedirs(tdir, exist_ok=True)
                for fn in fs:
                    try:
                        shutil.copy2(os.path.join(r0, fn), os.path.join(tdir, fn))
                        n += 1
                        size += os.path.getsize(os.path.join(r0, fn))
                    except Exception:
                        nfail += 1
            msg = (t('✔ [自动备份] ') if silent else '✔ ') + t('已备份到桌面「%s」（%d 个文件，%.1f MB）') % (os.path.basename(dst), n, size / 1048576.0)
            if nfail:
                msg += t('，%d 个文件被占用未复制') % nfail
            msg += t('；旧备份未改动')
            tool_lbl.setText(msg)
        except Exception as e:
            tool_lbl.setText(t('✘ 备份失败：%s') % e)

    btn_backup.clicked.connect(lambda: do_backup(False))

    def do_goto():
        try:
            x = float(ed_x.text().strip()); y = float(ed_y.text().strip()); z = float(ed_z.text().strip())
        except Exception:
            tool_lbl.setText(t('✘ 坐标没填对：X / Y / Z 都要填数字（可先点“读取当前”自动填入）'))
            return
        worker.req_q.put(('setpos', x, y, z))
        tool_lbl.setText(t('传送中…'))

    btn_goto.clicked.connect(do_goto)

    def toggle_top(checked):
        win.setWindowFlag(Qt.WindowStaysOnTopHint, bool(checked))
        win.show()

    top_cb.stateChanged.connect(toggle_top)

    def on_restore():
        for cb in sw_vars.values():
            cb.blockSignals(True); cb.setChecked(False); cb.blockSignals(False)
        for key, (en, sl, vl, div, nd) in slider_widgets.items():
            en.blockSignals(True); en.setChecked(False); en.blockSignals(False)
        for key, (en, sl, vl, div, nd) in boost_sl.items():
            en.blockSignals(True); en.setChecked(False); en.blockSignals(False)
        for cb in (cb_machine, cb_wind, cb_creative):
            cb.blockSignals(True); cb.setChecked(False); cb.blockSignals(False)
        byte_en.blockSignals(True); byte_en.setChecked(False); byte_en.blockSignals(False)
        sync_opt()
        worker.restore_req = True
        tool_lbl.setText(t('✔ 已关闭并还原所有修改'))

    btn_restore.clicked.connect(on_restore)

    def on_quit():
        try:
            save_state_now(force=True)
        except Exception:
            pass
        btn_quit.setEnabled(False)
        btn_quit.setText(t('正在还原…'))
        QApplication.processEvents()
        radar.enabled = False
        worker.stop_flag = True
        worker.join(timeout=3.0)
        app.quit()

    btn_quit.clicked.connect(on_quit)

    def _close_ev(e):
        on_quit()
    win.closeEvent = _close_ev

    # ============================================================ 雷达覆盖层
    class RadarOverlay(QWidget):
        def __init__(self):
            super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool |
                             Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
            self.setAttribute(Qt.WA_TranslucentBackground, True)
            self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            self.setAttribute(Qt.WA_ShowWithoutActivating, True)
            self.setFocusPolicy(Qt.NoFocus)
            self.setWindowTitle('AstroneerRadarOverlay')
            sg = QApplication.primaryScreen().geometry()
            self.setGeometry(sg)
            self._font = QFont('Microsoft YaHei UI', 9)
            self._font_b = QFont('Microsoft YaHei UI', 10, QFont.Bold)
            self._timer = QTimer(self)
            self._timer.timeout.connect(self._on_tick)
            self._timer.start(80)

        def _on_tick(self):
            if self.isVisible():
                self.update()

        def paintEvent(self, ev):
            fr = radar.frame
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing, True)
            w, h = self.width(), self.height()
            p.setFont(self._font_b)
            if fr is None:
                p.setPen(QColor(255, 210, 120, 230))
                p.drawText(26, 38, t('雷达 ESP：等待进入存档 / 采样中…'))
                p.end()
                return
            items = fr.get('items') or []
            cnt = {'res': 0, 'research': 0, 'corpse': 0, 'vehicle': 0, 'station': 0, 'beacon': 0}
            onscreen = []
            edges = {}
            for it in items:
                dist, x, y, z, label, cat = it
                cnt[cat] = cnt.get(cat, 0) + 1
                res, aux = rd.project((x, y, z), fr['cam'], w, h)
                cr, cu, depth = aux
                sx = sy = 0.0
                if res:
                    sx, sy, _d = res
                    if 16 <= sx <= w - 16 and 16 <= sy <= h - 16:
                        onscreen.append((dist, sx, sy, label, cat))
                        continue
                    if depth > 5.0:
                        dxs, dys = sx - w * 0.5, sy - h * 0.5
                    else:
                        dxs, dys = cr, -cu
                else:
                    dxs, dys = cr, -cu
                L = math.hypot(dxs, dys)
                if L < 1e-3:
                    dxs, dys, L = 0.0, 1.0, 1.0
                dxs /= L
                dys /= L
                # 屏幕外/身后的：每 15° 方向格只保留最近的一个，避免底部堆成一团
                bucket = int(round(math.atan2(dys, dxs) / (math.pi / 12)))
                prev = edges.get(bucket)
                if prev is None or dist < prev[0]:
                    edges[bucket] = (dist, dxs, dys, label, cat)

            p.setFont(self._font)
            fm = p.fontMetrics()

            def draw_label(sx, sy, label, dist, cat, anchor_dx=9, anchor_dy=-10):
                label = t(label)
                col = rd.CAT_COLOR.get(cat, (255, 255, 255))
                txt = '%s %dm' % (label, round(dist))
                tw = fm.width(txt) + 10
                th = fm.height() + 2
                tx = sx + anchor_dx
                ty = sy + anchor_dy
                if anchor_dx > 0 and tx + tw > w - 6:
                    tx = sx - tw - anchor_dx
                if anchor_dx < 0 and tx < 6:
                    tx = sx - anchor_dx
                if ty < 4:
                    ty = 4
                if ty + th > h - 4:
                    ty = h - th - 4
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(8, 12, 18, 175))
                p.drawRoundedRect(QRectF(tx, ty, tw, th), 3, 3)
                p.setPen(QColor(col[0], col[1], col[2], 255))
                p.drawText(QPointF(tx + 5, ty + fm.ascent() + 1), txt)

            # 1) 屏幕内：从底部准星连线 + 圆点 + 标签（最近 32 个）
            for dist, sx, sy, label, cat in onscreen[:32]:
                col = rd.CAT_COLOR.get(cat, (255, 255, 255))
                p.setPen(QPen(QColor(col[0], col[1], col[2], 150), 1.2))
                p.drawLine(int(w * 0.5), h - 10, int(sx), int(sy))
                p.setPen(QPen(QColor(0, 0, 0, 200), 1))
                p.setBrush(QColor(col[0], col[1], col[2], 235))
                p.drawEllipse(QPointF(sx, sy), 4.2, 4.2)
                draw_label(sx, sy, label, dist, cat)

            # 2) 屏幕外 / 身后：边缘方向圆点 + 小箭头 + 标签（最多 20 个方向）
            for dist, dxs, dys, label, cat in sorted(edges.values(), key=lambda t: t[0])[:20]:
                col = rd.CAT_COLOR.get(cat, (255, 255, 255))
                mx = min((w * 0.5 - 90) / max(abs(dxs), 1e-3), (h * 0.5 - 70) / max(abs(dys), 1e-3))
                ex_ = w * 0.5 + dxs * mx
                ey_ = h * 0.5 + dys * mx
                p.setPen(QPen(QColor(0, 0, 0, 180), 1))
                p.setBrush(QColor(col[0], col[1], col[2], 220))
                p.drawEllipse(QPointF(ex_, ey_), 5.5, 5.5)
                p.setPen(QPen(QColor(col[0], col[1], col[2], 235), 2.0))
                ax, ay = ex_ + dxs * 12, ey_ + dys * 12
                p.drawLine(QPointF(ex_, ey_), QPointF(ax, ay))
                draw_label(ax, ay, label, dist, cat, anchor_dx=(8 if dxs >= 0 else -8), anchor_dy=-8)

            p.setFont(self._font_b)
            p.setPen(QColor(160, 215, 255, 235))
            hdr = t('雷达 ESP  ≤%dm   屏幕内 %d / 边缘 %d · 资源 %d / 研究 %d / 尸体 %d / 载具 %d / 研究仓 %d / 信标 %d') % (
                int(radar.max_dist), min(len(onscreen), 32), min(len(edges), 20),
                cnt.get('res', 0), cnt.get('research', 0), cnt.get('corpse', 0),
                cnt.get('vehicle', 0), cnt.get('station', 0), cnt.get('beacon', 0))
            if getattr(radar, 'res_filter', ''):
                hdr += t('  · 只找：%s') % t(radar.res_filter)
            p.drawText(22, 34, hdr)

            # 3) 右侧「最近目标」侧栏列表（最近 12 个，按距离排序）
            if items:
                p.setFont(self._font)
                fm2 = p.fontMetrics()
                rows = items[:12]
                row_h = fm2.height() + 5
                sx0 = w - 268
                sy0 = 58
                bh = row_h * (len(rows) + 1) + 12
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(8, 12, 18, 165))
                p.drawRoundedRect(QRectF(sx0, sy0, 252, bh), 6, 6)
                p.setPen(QColor(160, 215, 255, 240))
                p.setFont(self._font_b)
                p.drawText(QPointF(sx0 + 10, sy0 + row_h), t('最近目标（共 %d 个）') % len(items))
                p.setFont(self._font)
                yy = sy0 + row_h + 6
                for i2, it in enumerate(rows):
                    dist2, _x, _y, _z, label2, cat2 = it
                    label2 = t(label2)
                    col = rd.CAT_COLOR.get(cat2, (255, 255, 255))
                    p.setPen(QColor(col[0], col[1], col[2], 245))
                    nm = label2 if len(label2) <= 12 else label2[:12] + '…'
                    p.drawText(QPointF(sx0 + 10, yy + fm2.ascent()), '%2d  %s' % (i2 + 1, nm))
                    dtxt = '%dm' % round(dist2)
                    p.drawText(QPointF(sx0 + 252 - 12 - fm2.width(dtxt), yy + fm2.ascent()), dtxt)
                    yy += row_h
            p.end()

    overlay = RadarOverlay()

    def sync_radar(*_):
        radar.enabled = bool(cb_radar.isChecked())
        radar.cats = {'res': cb_res.isChecked(), 'research': cb_research.isChecked(), 'corpse': cb_corpse.isChecked(),
                      'vehicle': cb_vehicle.isChecked(), 'station': cb_station.isChecked(), 'beacon': cb_beacon.isChecked()}
        radar.max_dist = float(dist_spin.value())
        resfilter_box.setEnabled(bool(cb_resfilter.isChecked()))
        radar.res_filter = resfilter_box.currentText() if cb_resfilter.isChecked() else ''
        if radar.enabled:
            if not overlay.isVisible():
                overlay.show()
        else:
            overlay.hide()

    cb_radar.stateChanged.connect(sync_radar)
    cb_res.stateChanged.connect(sync_radar)
    cb_research.stateChanged.connect(sync_radar)
    cb_corpse.stateChanged.connect(sync_radar)
    cb_vehicle.stateChanged.connect(sync_radar)
    cb_station.stateChanged.connect(sync_radar)
    cb_beacon.stateChanged.connect(sync_radar)
    cb_resfilter.stateChanged.connect(sync_radar)
    resfilter_box.currentIndexChanged.connect(sync_radar)
    dist_spin.valueChanged.connect(sync_radar)

    # ---------- 雷达目标列表（双击传送，v2.4） ----------
    radar_tgts = []
    radar_sig = ['']

    def refresh_radar_list():
        fr = radar.frame
        items = (fr.get('items') or []) if fr else []
        rows = items[:40]
        sig = '|'.join('%s@%d' % (it[4], round(it[0])) for it in rows)
        if sig == radar_sig[0]:
            return
        radar_sig[0] = sig
        radar_tgts.clear()
        cur = radar_list.currentRow()
        radar_list.blockSignals(True)
        radar_list.clear()
        if not rows:
            radar_list.addItem(t('（开启雷达后这里会显示最近的目标）'))
        for i4, it in enumerate(rows):
            dist, x, y, z, label, cat = it
            radar_tgts.append((x, y, z))
            radar_list.addItem('%2d. %-12s %5dm' % (i4 + 1, t(label), round(dist)))
        if 0 <= cur < radar_list.count():
            radar_list.setCurrentRow(cur)
        radar_list.blockSignals(False)

    def radar_tp_selected(*_):
        i4 = radar_list.currentRow()
        if i4 < 0 or i4 >= len(radar_tgts):
            tool_lbl.setText(t('✘ 请先在列表里选中一个目标（先开启雷达）'))
            return
        x, y, z = radar_tgts[i4]
        worker.req_q.put(('setpos', float(x), float(y), float(z + 25.0)))
        tool_lbl.setText(t('传送中…'))

    radar_list.itemDoubleClicked.connect(radar_tp_selected)
    btn_tgt_tp.clicked.connect(radar_tp_selected)

    # ============================================================ 状态 HUD（v2.3）
    class StatusHud(QWidget):
        """屏幕左上角的半透明小面板：坐标 / 氧气 / 电量 / 生命（点击穿透、置顶）。"""

        def __init__(self):
            super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool |
                             Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
            self.setAttribute(Qt.WA_TranslucentBackground, True)
            self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            self.setAttribute(Qt.WA_ShowWithoutActivating, True)
            self.setFocusPolicy(Qt.NoFocus)
            self.setWindowTitle('AstroneerStatusHud')
            self.setGeometry(18, 18, 300, 154)
            self._font = QFont('Microsoft YaHei UI', 10)
            self._font_b = QFont('Microsoft YaHei UI', 10, QFont.Bold)
            self._timer = QTimer(self)
            self._timer.timeout.connect(self._on_tick)
            self._timer.start(150)

        def _on_tick(self):
            if self.isVisible():
                self.update()

        @staticmethod
        def _bar(frac):
            if frac is None or frac < 0:
                return ''
            k = int(round(max(0.0, min(1.0, frac)) * 10))
            return '█' * k + '░' * (10 - k)

        def paintEvent(self, ev):
            hud = worker.hud or {}
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing, True)
            w, h = self.width(), self.height()
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(8, 12, 18, 165))
            p.drawRoundedRect(QRectF(0, 0, w, h), 8, 8)
            p.setFont(self._font_b)
            p.setPen(QColor(160, 215, 255, 240))
            p.drawText(QPointF(12, 22), t('状态 HUD'))
            p.setFont(self._font)
            fm = p.fontMetrics()
            lh = fm.height() + 5
            y = 22 + lh
            pos = hud.get('pos')
            if pos:
                p.setPen(QColor(230, 235, 245, 245))
                p.drawText(QPointF(12, y), t('坐标  X %.0f  Y %.0f  Z %.0f') % (pos[0], pos[1], pos[2]))
            else:
                p.setPen(QColor(160, 170, 185, 220))
                p.drawText(QPointF(12, y), t('坐标  ——（等待进入存档）'))
            y += lh
            if pos:
                spd = hud.get('spd', -1.0)
                alt_txt = t('%.1f 米') % (pos[2] / 100.0)
                spd_txt = (t('%.1f 米/秒') % spd) if (spd is not None and spd >= 0) else '——'
                p.setPen(QColor(160, 215, 255, 235))
                p.drawText(QPointF(12, y), t('高度  %s    速度  %s') % (alt_txt, spd_txt))
            else:
                p.setPen(QColor(160, 170, 185, 220))
                p.drawText(QPointF(12, y), t('高度  ——    速度  ——'))
            y += lh
            ox = hud.get('ox')
            if ox is not None and ox >= 0:
                col = (120, 235, 150) if ox >= 0.35 else (255, 110, 110)
                p.setPen(QColor(*col, 245))
                p.drawText(QPointF(12, y), t('氧气  %s  %d%%') % (self._bar(ox), round(ox * 100)))
            else:
                p.setPen(QColor(160, 170, 185, 220))
                p.drawText(QPointF(12, y), t('氧气  ——'))
            y += lh
            pw, pcap = hud.get('pw'), hud.get('pcap')
            if pw is not None and pcap and pcap > 0:
                fr = pw / pcap
                col = (255, 215, 100) if fr >= 0.35 else (255, 110, 110)
                p.setPen(QColor(*col, 245))
                p.drawText(QPointF(12, y), t('电量  %s  %d%%') % (self._bar(fr), round(fr * 100)))
            else:
                p.setPen(QColor(160, 170, 185, 220))
                p.drawText(QPointF(12, y), t('电量  ——'))
            y += lh
            hp, mhp = hud.get('hp'), hud.get('mhp')
            if hp is not None and hp >= 0 and mhp and mhp > 0:
                fr = hp / mhp
                p.setPen(QColor(255, 120, 120, 245))
                p.drawText(QPointF(12, y), t('生命  %s  %d%%') % (self._bar(fr), round(fr * 100)))
            else:
                p.setPen(QColor(160, 170, 185, 220))
                p.drawText(QPointF(12, y), t('生命  ——'))
            p.end()

    status_hud = StatusHud()

    def sync_hud(*_):
        if cb_hud.isChecked():
            status_hud.show()
        else:
            status_hud.hide()

    cb_hud.stateChanged.connect(sync_hud)

    # ============================================================ 自动备份（v2.4）
    _src_save = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Astro', 'Saved', 'SaveGames')
    _bak_sig = [None]
    _bak_busy = [False]

    def _save_sig():
        try:
            out = []
            for fn in sorted(os.listdir(_src_save)):
                p = os.path.join(_src_save, fn)
                if os.path.isfile(p):
                    stt = os.stat(p)
                    out.append((fn, stt.st_size, stt.st_mtime_ns))
            return tuple(out)
        except Exception:
            return None

    def _auto_backup_tick():
        if not cb_autobak.isChecked():
            _bak_sig[0] = None
            return
        sig = _save_sig()
        if sig is None:
            return
        if _bak_sig[0] is None:
            _bak_sig[0] = sig        # 刚勾上 / 刚启动：先记基线，不立刻备份
            return
        if sig != _bak_sig[0]:
            _bak_sig[0] = sig
            if not _bak_busy[0]:
                _bak_busy[0] = True
                try:
                    do_backup(silent=True)
                finally:
                    _bak_busy[0] = False

    ab_timer = QTimer(win)
    ab_timer.timeout.connect(_auto_backup_tick)
    ab_timer.start(12000)
    cb_autobak.stateChanged.connect(lambda *_: _bak_sig.__setitem__(0, None))

    # ============================================================ 记住上次设置（v2.4）
    def collect_state():
        return {
            'lang': LANG,
            'sw': {k: bool(cb.isChecked()) for k, cb in sw_vars.items()},
            'sl': {k: [bool(en.isChecked()), int(sl.value())] for k, (en, sl, vl, div, nd) in slider_widgets.items()},
            'bsp': {k: [bool(en.isChecked()), int(sl.value())] for k, (en, sl, vl, div, nd) in boost_sl.items()},
            'boost_cb': {'machine': bool(cb_machine.isChecked()), 'wind': bool(cb_wind.isChecked()),
                         'creative': bool(cb_creative.isChecked())},
            'bytes': [bool(byte_en.isChecked()), byte_val.text()],
            'hotkeys': {act: hk_edits[act].keySequence().toString() for act, _l in HK_ACTIONS},
            'autobak': bool(cb_autobak.isChecked()),
            'hud': bool(cb_hud.isChecked()),
            'radar': [bool(cb_radar.isChecked()), int(dist_spin.value())],
            'vac_r': int(vac_radius.value()),
            'remember': bool(cb_remember.isChecked()),
        }

    def apply_state(st):
        if not isinstance(st, dict):
            return
        sw = st.get('sw') or {}
        for k, cb in sw_vars.items():
            if k in sw:
                cb.blockSignals(True); cb.setChecked(bool(sw[k])); cb.blockSignals(False)
        sls = st.get('sl') or {}
        for k, (en, sl, vl, div, nd) in slider_widgets.items():
            v = sls.get(k)
            if isinstance(v, (list, tuple)) and len(v) == 2:
                en.blockSignals(True); en.setChecked(bool(v[0])); en.blockSignals(False)
                sl.blockSignals(True); sl.setValue(int(v[1])); sl.blockSignals(False)
        bsp = st.get('bsp') or {}
        for k, (en, sl, vl, div, nd) in boost_sl.items():
            v = bsp.get(k)
            if isinstance(v, (list, tuple)) and len(v) == 2:
                en.blockSignals(True); en.setChecked(bool(v[0])); en.blockSignals(False)
                sl.blockSignals(True); sl.setValue(int(v[1])); sl.blockSignals(False)
        bc = st.get('boost_cb') or {}
        for cb, kk in ((cb_machine, 'machine'), (cb_wind, 'wind'), (cb_creative, 'creative')):
            if kk in bc:
                cb.blockSignals(True); cb.setChecked(bool(bc[kk])); cb.blockSignals(False)
        by = st.get('bytes')
        if isinstance(by, (list, tuple)) and len(by) == 2:
            byte_en.blockSignals(True); byte_en.setChecked(bool(by[0])); byte_en.blockSignals(False)
            byte_val.blockSignals(True); byte_val.setText(str(by[1])); byte_val.blockSignals(False)
        if isinstance(st.get('hotkeys'), dict):
            for act, _l in HK_ACTIONS:
                if isinstance(st['hotkeys'].get(act), str):
                    hk_edits[act].blockSignals(True)
                    hk_edits[act].setKeySequence(QKeySequence(st['hotkeys'][act]))
                    hk_edits[act].blockSignals(False)
        for key, cb in (('autobak', cb_autobak), ('hud', cb_hud)):
            if key in st:
                cb.blockSignals(True); cb.setChecked(bool(st[key])); cb.blockSignals(False)
        rdst = st.get('radar')
        if isinstance(rdst, (list, tuple)) and len(rdst) == 2:
            cb_radar.blockSignals(True); cb_radar.setChecked(bool(rdst[0])); cb_radar.blockSignals(False)
            dist_spin.blockSignals(True); dist_spin.setValue(int(rdst[1])); dist_spin.blockSignals(False)
        if 'vac_r' in st:
            try:
                vac_radius.setValue(int(st['vac_r']))
            except Exception:
                pass
        _bak_sig[0] = None
        sync_opt()
        sync_radar()
        sync_hud()

    _st_last = ['']

    def save_state_now(force=False):
        if not cb_remember.isChecked():
            return
        try:
            stt = collect_state()
            s = json.dumps(stt, ensure_ascii=False, sort_keys=True)
        except Exception:
            return
        if force or s != _st_last[0]:
            _st_last[0] = s
            _save_json(CFG_STATE, stt)

    st_timer = QTimer(win)
    st_timer.timeout.connect(save_state_now)
    st_timer.start(2000)

    # ============================================================ 全局热键
    class HotkeyFilter(QAbstractNativeEventFilter):
        def __init__(self, cb):
            super().__init__()
            self.cb = cb
            self._last = {}

        def nativeEventFilter(self, eventType, message):
            # 同一条 WM_HOTKEY 会以 generic + dispatcher 两种事件各到达一次，只处理 generic 并去重
            try:
                if bytes(eventType) == b'windows_generic_MSG':
                    msg = ctypes.cast(int(message), ctypes.POINTER(MSG)).contents
                    if msg.message == 0x0312:   # WM_HOTKEY
                        hid = int(msg.wParam)
                        now = time.time()
                        if now - self._last.get(hid, 0.0) > 0.3:
                            self._last[hid] = now
                            self.cb(hid)
            except Exception:
                pass
            return False, 0

    hk_map = {}      # hid -> action
    hk_ids = []      # 已注册的 hid

    def qtkey_to_vk(key):
        if 0x30 <= key <= 0x39 or 0x41 <= key <= 0x5A:
            return key
        if 0x01000030 <= key <= 0x0100003B:      # F1..F12
            return 0x70 + (key - 0x01000030)
        special = {Qt.Key_Space: 0x20, Qt.Key_Tab: 0x09, Qt.Key_Insert: 0x2D, Qt.Key_Delete: 0x2E,
                   Qt.Key_Home: 0x24, Qt.Key_End: 0x23, Qt.Key_PageUp: 0x21, Qt.Key_PageDown: 0x22,
                   Qt.Key_Up: 0x26, Qt.Key_Down: 0x28, Qt.Key_Left: 0x25, Qt.Key_Right: 0x27,
                   Qt.Key_Backspace: 0x08, Qt.Key_Return: 0x0D, Qt.Key_Enter: 0x0D}
        return special.get(key, 0)

    def seq_to_win(text):
        """把 QKeySequence 文本（如 Alt+1 / Ctrl+F2）转成 win32 (mods, vk)"""
        try:
            seq = QKeySequence(text)
            if seq.count() == 0:
                return None
            kv = int(seq[0])
            mods = 0
            if kv & int(Qt.ALT):
                mods |= 0x0001
            if kv & int(Qt.CTRL):
                mods |= 0x0002
            if kv & int(Qt.SHIFT):
                mods |= 0x0004
            if kv & int(Qt.META):
                mods |= 0x0008
            vk = qtkey_to_vk(kv & 0x01FFFFFF)
            if not vk:
                return None
            return mods, vk
        except Exception:
            return None

    def apply_hotkeys():
        """按「设置」页里的组合键重新注册全局热键，返回成功注册的个数"""
        for hid in hk_ids:
            try:
                user32.UnregisterHotKey(hwnd, hid)
            except Exception:
                pass
        hk_ids.clear()
        hk_map.clear()
        okn = 0
        for i3, (act, _lab) in enumerate(HK_ACTIONS):
            txt = hk_edits[act].keySequence().toString().strip()
            if not txt:
                continue
            r = seq_to_win(txt)
            if not r:
                continue
            mods, vk = r
            hid = i3 + 1
            try:
                if user32.RegisterHotKey(hwnd, hid, mods, vk):
                    hk_ids.append(hid)
                    hk_map[hid] = act
                    okn += 1
            except Exception:
                pass
        return okn

    def on_hotkey(hid):
        act = hk_map.get(hid)
        if not act:
            return
        if act in sw_vars:
            cb = sw_vars[act]
            cb.setChecked(not cb.isChecked())
        elif act == 'savepos':
            btn_savepos.click()
        elif act == 'tp':
            btn_tp.click()
        elif act == 'flyup':
            btn_flyup.click()
        elif act == 'gohome':
            btn_gohome.click()
        elif act == 'vacuum':
            btn_vacuum.click()
        elif act == 'togglewin':
            if win.isVisible():
                win.hide()
            else:
                win.show()
                win.raise_()

    hk_filter = HotkeyFilter(on_hotkey)
    app.installNativeEventFilter(hk_filter)
    win.show()
    app.processEvents()
    hwnd = int(win.winId())

    def _hk_apply_clicked():
        n = apply_hotkeys()
        tool_lbl.setText(t('✔ 已应用热键：成功注册 %d 个（若少于设置的数量，可能是组合键被占用）') % n)

    def _hk_def_clicked():
        for act, _lab in HK_ACTIONS:
            hk_edits[act].blockSignals(True)
            hk_edits[act].setKeySequence(QKeySequence(HK_DEFAULT.get(act, '')))
            hk_edits[act].blockSignals(False)
        n = apply_hotkeys()
        tool_lbl.setText(t('✔ 已恢复默认热键（成功注册 %d 个）') % n)

    btn_hk_apply.clicked.connect(_hk_apply_clicked)
    btn_hk_def.clicked.connect(_hk_def_clicked)
    apply_hotkeys()
    if cfg0 and cfg0.get('remember', True):
        try:
            apply_state(cfg0)
        except Exception:
            pass
    try:
        scr_g = QApplication.primaryScreen().availableGeometry()
        if win.height() > scr_g.height() - 30:
            win.resize(win.width(), max(560, scr_g.height() - 40))
        fr0 = win.frameGeometry()
        fr0.moveCenter(scr_g.center())
        win.move(fr0.topLeft())
    except Exception:
        pass

    def poll():
        status_lbl.setText(worker.status)
        try:
            refresh_radar_list()
        except Exception:
            pass
        while True:
            try:
                ok, msg = worker.spawn_reply.get_nowait()
            except queue.Empty:
                break
            spawn_res_lbl.setText(('✔ ' if ok else '✘ ') + msg)
        while True:
            try:
                rep = worker.req_reply.get_nowait()
            except queue.Empty:
                break
            ok, msg = rep[0], rep[1]
            extra = rep[2] if len(rep) > 2 else None
            if ok and isinstance(extra, tuple) and len(extra) == 5 and extra[0] == 'bm':
                nm = extra[1] or (t('书签 %d') % (len(bms) + 1))
                bms.append({'name': nm, 'x': extra[2], 'y': extra[3], 'z': extra[4]})
                _save_json(CFG_BM, bms)
                refresh_bm()
                bm_name.setText('')
                tool_lbl.setText(t('✔ 已记录书签「%s」 (%.0f, %.0f, %.0f)') % (nm, extra[2], extra[3], extra[4]))
                continue
            if ok and isinstance(extra, tuple) and len(extra) == 3:
                ed_x.setText('%.1f' % extra[0])
                ed_y.setText('%.1f' % extra[1])
                ed_z.setText('%.1f' % extra[2])
            tool_lbl.setText(msg if msg.startswith('✔') else ('✘ ' + msg if not ok else msg))

    timer = QTimer(win)
    timer.timeout.connect(poll)
    timer.start(150)

    ret = app.exec_()
    radar.enabled = False
    radar.stop_flag = True
    for hid in list(hk_ids):
        try:
            user32.UnregisterHotKey(hwnd, hid)
        except Exception:
            pass
    worker.stop_flag = True
    worker.join(timeout=1.5)
    sys.exit(ret)


if __name__ == '__main__':
    main()