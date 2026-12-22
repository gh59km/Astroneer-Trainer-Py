# -*- coding: utf-8 -*-
"""
Astroneer 雷达 ESP 采样模块 v1.0
================================
后台线程以 ~5Hz 读取：
  · 相机 POV：PlayerCameraManager.CameraCachePrivate(+0x10) → (x,y,z,pitch,yaw,roll,fov)
  · 角色位置：Pawn.RootComponent + 0x1E0
  · PersistentLevel 的 Actors 列表（+0x98 数据指针，+0xA0 数量）
按类别挑出：资源矿（ResourceNugget*）、研究物（Researchable*/Research_T2Static*）、尸体/背包（AstroCorpse*），
算出世界坐标并投影到屏幕，供 GUI 的全屏透明覆盖层绘制。

投影公式与开源项目 TheDarkGuardian/Astroneer-Trainer 的 TracerCanvas 相同（UE4 FRotationMatrix）。
"""

import math
import struct
import threading
import time

import astro_spawn as sp
from astro_i18n import t

# 物品类型类名 → 中文名（复用刷物品目录里的中文名，如 Graphite_C → 石墨）
TYPE_NAME_CN = {}
for _cat_items in sp.CATALOG.values():
    for _nm, _cls in _cat_items:
        TYPE_NAME_CN[_cls] = _nm.strip()

CAT_COLOR = {
    'res': (90, 235, 130),      # 绿
    'research': (90, 200, 255),  # 青蓝
    'corpse': (255, 165, 70),    # 橙
    'vehicle': (255, 120, 225),  # 粉
    'station': (255, 230, 90),   # 黄
    'beacon': (255, 105, 105),   # 红
}
CAT_LABEL = {'res': t('资源'), 'research': t('研究物'), 'corpse': t('尸体'),
             'vehicle': t('载具'), 'station': t('研究仓'), 'beacon': t('信标')}

# 载具类名 → 中文名（雷达用，其他名字走 prettify）
VEHICLE_CN = {
    'RoverT2_C': t('拖拉机'), 'Rover_Large_C': t('大型探测车'), 'Rover_XL_C': t('超大探测车'),
    'Rover_C': t('探测车'), 'Trailer_C': t('拖车'), 'VTOL_C': t('VTOL 飞行器'),
    'Shuttle_Small_C': t('小型穿梭机'), 'Shuttle_Large_C': t('大型穿梭机'), 'Shuttle_Medium_C': t('中型穿梭机'),
}
# 信标类名 → 中文名
BEACON_CN = {
    'Beacon_Small_C': t('信标'), 'Beacon_Small_Item_C': t('信标（便携）'), 'Beacon_Home_C': t('基地信标'),
    'Beacon_Shuttle_C': t('穿梭机信标'), 'Beacon_MissionReward_C': t('任务信标'), 'Beacon_Story_C': t('剧情信标'),
    'Beacon_Buddy_C': t('伙伴信标'), 'Beacon_Corpse_C': t('尸体信标'),
}

# 已知的研究物/资源的前缀（按顺序匹配）
_PREFIX_STRIP = (
    'ResourceNugget_', 'ResourceNugget', 'Researchable_', 'ResearchableItem_',
    'Research_T2Static_', 'Research_T1Static_', 'AstroCorpse_', 'Astro_Pack_',
)


def prettify(name):
    s = name
    for suf in ('_C', '_IT_C', '_BP_C'):
        if s.endswith(suf):
            s = s[:-len(suf)]
    for pre in _PREFIX_STRIP:
        if s.startswith(pre):
            s = s[len(pre):]
            break
    s = s.replace('_', ' ').strip()
    if not s:
        s = name
    if len(s) > 22:
        s = s[:22] + '…'
    return s


def project(world_xyz, cam, width, height):
    """世界坐标 → 屏幕坐标。返回 ((sx, sy, depth) 或 None, (camRight, camUp, depth))"""
    cx, cy, cz, pitch, yaw, roll, fov = cam
    pr = pitch * (math.pi / 180.0)
    yr = yaw * (math.pi / 180.0)
    rr = roll * (math.pi / 180.0)
    sp_, cp = math.sin(pr), math.cos(pr)
    sy, cyy = math.sin(yr), math.cos(yr)
    sr, cr = math.sin(rr), math.cos(rr)
    # UE4 FRotationMatrix 的 Forward / Right / Up
    fx = cp * cyy
    fy = cp * sy
    fz = sp_
    rx = sr * sp_ * cyy - cr * sy
    ry = sr * sp_ * sy + cr * cyy
    rz = -sr * cp
    ux = -(cr * sp_ * cyy + sr * sy)
    uy = cyy * sr - cr * sp_ * sy
    uz = cr * cp
    dx = world_xyz[0] - cx
    dy = world_xyz[1] - cy
    dz = world_xyz[2] - cz
    depth = dx * fx + dy * fy + dz * fz
    cam_right = dx * rx + dy * ry + dz * rz
    cam_up = dx * ux + dy * uy + dz * uz
    fovr = math.radians(max(30.0, min(150.0, fov)))
    focal = (width * 0.5) / math.tan(fovr * 0.5)
    if depth <= 5.0:
        return None, (cam_right, cam_up, depth)
    sx = width * 0.5 + cam_right * focal / depth
    sy_ = height * 0.5 - cam_up * focal / depth
    return (sx, sy_, depth), (cam_right, cam_up, depth)


class RadarWorker(threading.Thread):
    def __init__(self, worker):
        super().__init__(daemon=True)
        self.worker = worker          # CheatWorker（读 .ue / .g）
        self.enabled = False
        self.cats = {'res': True, 'research': True, 'corpse': True,
                     'vehicle': True, 'station': True, 'beacon': True}
        self.res_filter = ''          # 只显示这个中文名的资源（空=全部）
        self.max_dist = 1500.0
        self.frame = None             # {'cam': (...), 'pawn': (...), 'items': [...], 't': ...}
        self.stop_flag = False
        self._cls_cache = {}
        self._off_cache = {}
        self._lbl_cache = {}
        self._actors = []
        self._last_actor_scan = 0.0

    # ------------------------------------------------------------ 每帧采样
    def run(self):
        while not self.stop_flag:
            if not self.enabled:
                self.frame = None
                time.sleep(0.25)
                continue
            try:
                self._tick()
            except Exception:
                self.frame = None
            time.sleep(0.18)

    def _tick(self):
        w = self.worker
        ue, g = w.ue, w.g
        if ue is None or g is None or not g.ok:
            self.frame = None
            return
        # 相机 POV
        cam_mgr = ue.read_obj(g.pc, 'PlayerCameraManager')
        if not cam_mgr:
            self.frame = None
            return
        cp = ue.prop(cam_mgr, 'CameraCachePrivate') or ue.prop(cam_mgr, 'CameraCache')
        if not cp:
            self.frame = None
            return
        raw = ue.t.read(cam_mgr + cp['offset'] + 0x10, 28)
        if not raw:
            self.frame = None
            return
        cam = struct.unpack('<7f', raw)
        if not (20.0 < cam[6] < 160.0) or not (-1e7 < cam[0] < 1e7):
            self.frame = None
            return
        pawn_pos = None
        root_p = ue.read_obj(g.pawn, 'RootComponent')
        if root_p:
            r3 = ue.t.read(root_p + 0x1E0, 12)
            if r3:
                pawn_pos = struct.unpack('<3f', r3)
        if pawn_pos is None:
            pawn_pos = (cam[0], cam[1], cam[2])
        # 偏移量缓存
        if not self._off_cache:
            pr = ue.prop(g.pawn, 'RootComponent')
            if not pr:
                self.frame = None
                return
            self._off_cache['root'] = pr['offset']
            # 找一个 RootComponent 实例的 AttachParent 偏移
            ap = ue.prop(root_p, 'AttachParent') if root_p else None
            self._off_cache['attach'] = ap['offset'] if ap else 0
        root_off = self._off_cache['root']
        attach_off = self._off_cache['attach']
        actors, ue2 = self._get_actors(ue, g)
        if not actors:
            self.frame = None
            return

        cats = self.cats
        maxd = float(self.max_dist)
        cc = self._cls_cache
        items = []
        # 每帧只读 actor 列表；坐标读取只对匹配的类别
        for a in actors:
            if not a:
                continue
            cls = ue.u64(a + 0x10)
            info = cc.get(cls)
            if info is None:
                cname = ue.obj_name(cls) if cls else ''
                cat = None
                if cname.startswith('ResourceNugget'):
                    cat = 'res'
                elif cname.startswith('Researchable') or cname.startswith('Research_T2Static') or cname.startswith('Research_T1Static'):
                    cat = 'research'
                elif cname.startswith('Astro_Pack_'):
                    cat = 'corpse'
                elif 'AstroCorpse' in cname:
                    cat = 'corpse'
                elif cname.startswith(('Rover', 'VTOL', 'Shuttle_', 'Trailer')) and not any(
                        x in cname for x in ('Slot', 'Cable', 'Seat', 'Wreck', 'Body', 'Platform', 'Upgrade', 'Cam')):
                    cat = 'vehicle'
                elif cname.startswith('ResearchModule') and 'ControlPanel' not in cname:
                    cat = 'station'
                elif cname.startswith('Beacon_') and 'LandingPad' not in cname:
                    cat = 'beacon'
                if cat == 'res':
                    label = prettify(cname)
                elif cat == 'corpse':
                    label = t('遗失背包') if cname.startswith('Astro_Pack_') else t('尸体')
                elif cat == 'vehicle':
                    label = VEHICLE_CN.get(cname) or prettify(cname)
                elif cat == 'station':
                    label = t('研究仓')
                elif cat == 'beacon':
                    label = BEACON_CN.get(cname) or (t('信标 ') + prettify(cname.replace('Beacon_', '')))
                else:
                    label = prettify(cname)
                info = (cat, label) if cat else (None, '')
                cc[cls] = info
            cat, label = info
            if not cat or not cats.get(cat):
                continue
            root = ue.u64(a + root_off)
            if not root:
                continue
            if attach_off:
                ap = ue.u64(root + attach_off)
                if ap and cat != 'research':
                    # 资源/背包被装在平台或背包上的不显示（研究物钉在地上，放行）
                    continue
            rp = ue.t.read(root + 0x1E0, 12)
            if not rp:
                continue
            x, y, z = struct.unpack('<3f', rp)
            if abs(x) < 1.0 and abs(y) < 1.0 and abs(z) < 1.0:
                continue
            dx = x - pawn_pos[0]
            dy = y - pawn_pos[1]
            dz = z - pawn_pos[2]
            dist = math.sqrt(dx * dx + dy * dy + dz * dz) / 100.0
            if dist > maxd:
                continue
            if cat == 'res':
                label = self._res_label(ue, a, label)
                rf = self.res_filter
                if rf and label != rf:
                    continue
            items.append((dist, x, y, z, label, cat))
        items.sort(key=lambda t: t[0])
        self.frame = {'cam': cam, 'pawn': pawn_pos, 'items': items[:60], 't': time.time()}

    def _res_label(self, ue, actor, default):
        """资源矿的真实名字：读 actor.ItemComponent.ItemType → 对象名（如 Graphite_C）→ 中文名。"""
        lbl = self._lbl_cache.get(actor)
        if lbl is not None:
            return lbl
        out = default
        try:
            off = self._off_cache.get('ic')
            if off is None:
                cls = ue.u64(actor + 0x10)
                pr = (ue.props(cls) or {}).get('ItemComponent') if cls else None
                off = pr['offset'] if pr else 0
                self._off_cache['ic'] = off
            if off:
                ic = ue.u64(actor + off)
                if ic:
                    it = ue.read_obj(ic, 'ItemType')
                    if it:
                        nm = ue.obj_name(it)
                        out = TYPE_NAME_CN.get(nm) or prettify(nm)
        except Exception:
            pass
        self._lbl_cache[actor] = out
        return out

    def _get_actors(self, ue, g):
        """取 PersistentLevel 的 Actors 列表，0.8 秒刷新一次。"""
        now = time.time()
        if now - self._last_actor_scan < 0.8 and self._actors:
            return self._actors, ue
        self._last_actor_scan = now
        pl = ue.read_obj(g.world, 'PersistentLevel')
        if not pl:
            return [], ue
        ad = ue.u64(pl + 0x98)
        cnt = ue.i32(pl + 0xA0)
        if not ad or cnt <= 0 or cnt > 200000:
            self._actors = []
            return [], ue
        raw = ue.t.read(ad, cnt * 8)
        if not raw:
            self._actors = []
            return [], ue
        self._actors = list(struct.unpack('<%dQ' % cnt, raw))
        return self._actors, ue