# -*- coding: utf-8 -*-
"""
Astroneer 修改器 多语言模块 v2.7
================================
用法：
    from astro_i18n import t, LANG, is_en, set_lang, save_lang, restart_app

· 界面上的中文文案统一写成 t('中文原文')；
· LANG == 'zh' 时 t() 原样返回中文；LANG == 'en' 时查词典返回英文；
· 语言保存在同目录 astro_config.json 的 "lang" 字段（zh / en），默认 zh；
· 切换语言后调用 restart_app() 重启程序生效（避免运行中重建整套 UI 的风险）。

注意：词典的 key 必须与源码里的字符串字面量完全一致（包括全角括号、空格、\n）。
"""

import os
import sys
import json


def app_dir():
    """程序所在目录（打包成 exe 后是 exe 所在目录，源码运行时是 py 所在目录）。"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


CFG_STATE = os.path.join(app_dir(), 'astro_config.json')


def _read_lang():
    try:
        with open(CFG_STATE, 'r', encoding='utf-8') as f:
            d = json.load(f)
        v = str((d or {}).get('lang') or 'zh').strip().lower()
        return 'en' if v.startswith('en') else 'zh'
    except Exception:
        return 'zh'


LANG = _read_lang()


def is_en():
    return LANG == 'en'


def set_lang(lang):
    global LANG
    LANG = 'en' if str(lang).strip().lower().startswith('en') else 'zh'
    return LANG


def save_lang(lang):
    """把语言写进 astro_config.json（保留其它字段）。"""
    lang = set_lang(lang)
    d = {}
    try:
        with open(CFG_STATE, 'r', encoding='utf-8') as f:
            d = json.load(f)
        if not isinstance(d, dict):
            d = {}
    except Exception:
        d = {}
    d['lang'] = lang
    try:
        os.makedirs(os.path.dirname(CFG_STATE), exist_ok=True)
        with open(CFG_STATE, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return lang


def restart_app():
    """重启自己：打包环境重启 exe，源码环境重启 python + 脚本。"""
    import subprocess
    if getattr(sys, 'frozen', False):
        subprocess.Popen([sys.executable])
    else:
        subprocess.Popen([sys.executable, os.path.abspath(sys.argv[0])])
    os._exit(0)


def t(s):
    """翻译一条文案；非英文模式或词典里没有时原样返回。"""
    if LANG == 'zh' or not isinstance(s, str):
        return s
    return EN.get(s, s)


# ---------------------------------------------------------------- 英文词典
EN = {
    # ============================================================ astro_gui.py · 主界面
    'Astroneer 修改器 v2.7': 'Astroneer Trainer v2.7',
    '✦ ASTRONEER 修改器': '✦ ASTRONEER TRAINER',
    '窗口置顶': 'Always on top',
    '重新连接': 'Reconnect',

    '正在查找游戏进程…': 'Looking for the game process…',
    '未找到游戏进程：请先打开游戏并进入存档': 'Game process not found: open the game and enter a save first',
    '已连接（PID %d），等待进入存档…': 'PID %d, waiting…',
    '连接失败：%s（请确认以管理员身份运行）': 'Connection failed: %s (make sure you run as administrator)',
    '游戏已退出，等待重新启动…': 'Game exited, waiting for it to restart…',
    '已连接（PID %d）—— 请在游戏里进入存档…': 'PID %d — enter a save',
    '已连接（PID %d）· 已进入存档': 'PID %d · In save',
    '运行出错：': 'Runtime error: ',
    '还没进入存档': 'Not in a save yet',
    '%s：还没进入存档': '%s: not in a save yet',
    '%s：%s': '%s: %s',
    '%s：出错 %s': '%s: error %s',

    # ---- 作弊页
    '作弊': 'Cheats',
    '作弊开关（勾选立刻生效，取消自动还原）': 'Cheat switches (tick = instant, untick = restore)',
    '无敌（无限生命）': 'God mode (infinite health)',
    '无限氧气': 'Infinite oxygen',
    '无限能量（电池/变形枪/滑板）': 'Infinite power (battery / terrain tool / hoverboard)',
    '无摔落伤害': 'No fall damage',
    '免费+秒造物品（背包打印机）': 'Free + instant crafting (backpack printer)',
    '全部打印机免费+秒造（基地机器）': 'All printers free + instant (base machines)',
    '无限燃料（喷气背包/推进器/载具）': 'Infinite fuel (jetpack / thrusters / vehicles)',
    '无视地形硬度（硬土随便挖）': 'Ignore terrain hardness (dig anything)',
    '永久白天（锁太阳）': 'Permanent daytime (freeze the sun)',
    '关闭风暴': 'Disable storms',
    '自动回氧/回电（低于35%补满）': 'Auto-refill O2 / power (below 35%)',
    '解锁全部图纸（研究目录）': 'Unlock all blueprints (catalog)',
    '自由飞行（WASD 朝镜头方向全向飞 · 空格升 / Ctrl降 · 松开悬停）':
        'Free flight (WASD along camera · Space up / Ctrl down)',
    '数值调节（先勾“启用”，再拖滑块）': 'Multipliers (tick “Enable”, then drag the slider)',
    '启用': 'Enable',
    '超级跳 倍率': 'Super jump',
    '超级速度 倍率': 'Super speed',
    '低重力 倍率': 'Low gravity',
    '游戏速度 倍率': 'Game speed',
    '灯光强度 倍率': 'Light intensity',
    '挖掘强度 倍率': 'Dig strength',
    '笔刷大小 倍率': 'Brush size',
    '作用范围 倍率': 'Tool range',
    '氧气消耗 倍率': 'Oxygen use',
    '研究字节': 'Research bytes',
    '锁定研究字节为：': 'Lock research bytes to:',
    '（低于此数会自动补满）': '(refilled automatically when below)',

    # ---- 强化页
    '强化': 'Boosts',
    '生产 / 研究加速': 'Production / research boost',
    '生产机器免电 + 秒完成（熔炉 / 化学实验室 / 大气冷凝器 / 土壤离心机 / 研究仓）':
        'Machines need no power + finish instantly (furnace / chemistry lab / atmospheric condenser / soil centrifuge / research chamber)',
    '研究速度倍率': 'Research speed',
    '电力强化': 'Power boost',
    '太阳光强度倍率': 'Sunlight strength',
    '风力强制最大（风力机满功率运转，发电输出 ×20）':
        'Force maximum wind (turbines at full power, output ×20)',
    '创造模式 / 喷气背包': 'Creative mode / jetpack',
    '创造模式总开关（免费氧气/燃料、无敌、无限背包电、全部物品已解锁、无视危险）':
        'Creative mode master switch (free O2 / fuel, god mode, infinite backpack power, everything unlocked, no hazards)',
    '喷气背包推力倍率': 'Jetpack thrust',
    '载具速度倍率（探测车 / 穿梭机 / 挂车）': 'Vehicle speed (rovers / shuttles / trailers)',
    '说明：① 机器秒完成 = 熔炉/化学实验室 不耗电 + 生产时间 0.02 秒；大气冷凝器 产气速度 ×500；土壤离心机 消耗/出料时间 0.02 秒；研究仓 研究速度 ×50。\n② 太阳光强度倍率直接放大太阳能板输出功率（实测 ×20 时 4 → 80）；风力强制最大把风力机输出固定为 ×20。\n③ 喷气背包推力倍率同时放大喷气背包 / 跳跃推进器的推力与速度上限（最高 ×20）。\n④ 载具速度倍率把探测车 / 穿梭机 / 挂车 的 MaxSpeed（默认 2400）×倍率（最高 ×20）。\n⑤ 创造模式总开关会同时打开：创造模式、全目录解锁、免费氧气、免费燃料、无视危险、无敌、无限背包电力；取消勾选会逐一还原成原来的值。':
        'Notes: ① Instant machines = furnace / chemistry lab use no power + 0.02 s production time; atmospheric condenser gas rate ×500; soil centrifuge consume/output time 0.02 s; research chamber research speed ×50.\n② Sunlight multiplier scales solar panel output directly (×20 measured 4 → 80); force max wind pins turbine output at ×20.\n③ Jetpack thrust also scales jetpack / jump-jet thrust and speed cap (max ×20).\n④ Vehicle speed multiplies MaxSpeed (default 2400) of rovers / shuttles / trailers (max ×20).\n⑤ The creative master switch turns on: creative mode, full catalog unlock, free oxygen, free fuel, no hazards, god mode, infinite backpack power; unticking restores each value one by one.',

    # ---- 刷物品页
    '刷物品': 'Spawn',
    '刷物品（直接生成在角色面前）': 'Spawn items (created right in front of your character)',
    '分类：': 'Category:',
    '物品：': 'Item:',
    '全部': 'All',
    '☆ 收藏': '☆ Fav',
    '★ 已收藏': '★ Fav''d',
    '收藏夹：': 'Favourites:',
    '生成收藏': 'Spawn fav',
    '移除收藏': 'Del fav',
    '（还没有收藏）': '(no favourites yet)',
    '已取消收藏「%s」': 'Removed “%s” from favourites',
    '★ 已收藏「%s」（保存在收藏夹下拉里）': '★ Favourited “%s” (kept in the favourites list)',
    '已移除收藏「%s」': 'Removed favourite “%s”',
    '正在生成「%s」…': 'Spawning “%s”…',
    '数量：': 'Count:',
    '打包成箱': 'Packaged',
    '生成在脚边（按 E 直接捡进背包/载具）': 'Spawn at your feet (press E to pick up)',
    '★ 生成物品': '★ Spawn item',
    '快捷生成：': 'Quick spawn:',
    '载具快捷：': 'Vehicles:',
    '系绳': 'Tether',
    '制氧机': 'Oxygenator',
    '爱氧机': 'Oxygenator',
    '拖拉机': 'Tractor',
    '大型探测车': 'Large rover',
    '大型穿梭机': 'Large shuttle',
    '悬浮滑板': 'Hoverboard',
    '请先在下拉框里选择一个物品': 'Pick an item in the dropdown first',
    '提示': 'Notice',

    # ---- 工具页
    '工具': 'Tools',
    '传送 / 保存点': 'Teleport / saved point',
    '保存位置': 'Save position',
    '传送回去': 'Teleport back',
    '向上飞 30 米': 'Fly up 30 m',
    '🏠 回基地': '🏠 Back to base',
    '↩ 回到传送前': '↩ Back to before teleport',
    '多坐标书签（可存多个地点，双击书签直接传送）': 'Bookmarks (store several places, double-click to teleport)',
    '书签名称（留空自动编号）': 'Bookmark name (blank = auto number)',
    '＋ 记录当前位置': '＋ Save current position',
    '➜ 传送到所选': '➜ Teleport to selected',
    '✕ 删除所选': '✕ Delete selected',
    '书签': 'Bookmark',
    '书签 %d': 'Bookmark %d',
    '✘ 请先在列表里选中一个书签': '✘ Select a bookmark in the list first',
    '已删除书签「%s」': 'Deleted bookmark “%s”',
    '记录坐标中…': 'Reading position…',
    '读取坐标中…': 'Reading position…',
    '自定义坐标传送（单位：厘米，1 米 = 100）': 'Teleport to custom coords (unit: cm, 1 m = 100)',
    '读取当前': 'Read current',
    '传送过去': 'Teleport',
    '资源 / 存档备份 / 状态 HUD': 'Resources / save backup / status HUD',
    '一键补满资源': 'Refill all resources',
    '🧲 吸取附近': '🧲 Vacuum nearby',
    '土壤拉满': 'Fill soil',
    '💾 一键备份当前存档到桌面': '💾 Backup save to Desktop',
    '存档变化时自动备份到桌面': 'Auto-backup on save',
    '显示状态 HUD（坐标 / 高度 / 速度 / 氧气 / 电量 / 生命）':
        'Show status HUD (pos / alt / O2 / power)',
    '任务 / 背包（v2.6 新增）': 'Missions / backpack (new in v2.6)',
    '查看任务状态': 'Show mission status',
    '🏁 一键完成全部任务': '🏁 Complete all missions',
    '把当前所有活跃任务按正常流程完成（发奖励 / 解锁后续任务）':
        'Finish all active missions (normal flow, rewards included)',
    '查看背包': 'Show backpack',
    '🎒 清空背包（丢到脚边）': '🎒 Empty backpack (drop at feet)',
    '清空背包（直接销毁）': 'Empty backpack (destroy)',
    '确认销毁': 'Confirm destroy',
    '直接销毁背包里的物品（不可恢复）？\n只想清出来可以点「丢到脚边」。':
        'Destroy the items in your backpack (irreversible)?\nTo just clear them out, use “drop at feet” instead.',
    '· 回基地 = 传到最近庇护所旁边的室外空地并自动落地（v2.6 修复：不再钻进建筑）；坐在座位/载具里先按 E 起身。\n· 吸取附近 = 把半径内散落的 资源矿 / 研究物 / 尸体·背包 / 全部（v2.6 新增下拉筛选）搬到脚前，走近按 E 捡起。\n· 任务 / 背包（v2.6）= 一键完成全部活跃任务（游戏自带流程）；清空背包资源格（丢到脚边 / 直接销毁）。\n· 自由飞行（v2.6 全向）= W/S 沿镜头方向前进后退、A/D 平移、空格升 / Ctrl 降、松开悬停；速度 = 800 ×「超级速度」倍率；关掉飞行会自动落地保护，落地后自动还原。\n· 土壤拉满 = 把变形枪土壤储量填到上限。热键在「设置」里自定义；传送后都可点「↩ 回到传送前」撤回。\n· 「一键备份当前存档到桌面」只新建不覆盖；勾「自动备份」后存档一保存就会自动复制一份。':
        '· Back to base = teleport to open ground beside the nearest shelter and auto-land (v2.6 fix: no longer inside buildings); get up first (press E) if seated.\n· Vacuum nearby = move scattered resources / research items / bodies·packs / all (v2.6 filter) within the radius to your feet, then walk over and press E.\n· Missions / backpack (v2.6) = complete every active mission (normal game flow); empty backpack resource slots (drop at feet / destroy).\n· Free flight (v2.6 omnidirectional) = W/S along the camera, A/D strafe, Space up / Ctrl down, release to hover; speed = 800 × super-speed multiplier; turning flight off enables landing protection automatically, which restores itself after landing.\n· Fill soil = fill the terrain tool soil canister. Hotkeys are customised in Settings; every teleport can be undone with “↩ Back to before teleport”.\n· “Back up current save to Desktop” only creates new folders, never overwrites; with auto-backup ticked, every save is copied automatically.',

    # ---- 雷达页
    '雷达': 'Radar',
    '雷达 ESP（全屏透明叠加层）': 'Radar ESP (full-screen overlay)',
    '开启雷达（在游戏画面上叠加显示物品位置）': 'Enable radar (draw item positions over the game screen)',
    '资源矿（绿）': 'Resources (green)',
    '研究物（青）': 'Research items (cyan)',
    '尸体 / 背包（橙）': 'Bodies / packs (orange)',
    '载具（粉）': 'Vehicles (pink)',
    '研究仓（黄）': 'Research chambers (yellow)',
    '信标（红）': 'Beacons (red)',
    '只找指定资源：': 'Only find:',
    '最远显示距离：': 'Max distance:',
    '米': 'm',
    ' 米': ' m',
    '雷达目标（开启雷达后实时刷新，双击直接传送过去）':
        'Radar targets (refreshed live, double-click to teleport)',
    '（开启雷达后这里会显示最近的目标）': '(nearest targets appear here once the radar is on)',
    '➜ 传送到所选目标': '➜ Teleport to selected target',
    '✘ 请先在列表里选中一个目标（先开启雷达）': '✘ Select a target in the list first (turn the radar on)',
    '最近目标（共 %d 个）': 'Nearest targets (%d)',
    '雷达 ESP  ≤%dm   屏幕内 %d / 边缘 %d · 资源 %d / 研究 %d / 尸体 %d / 载具 %d / 研究仓 %d / 信标 %d':
        'Radar ESP  ≤%dm   on-screen %d / edge %d · res %d / research %d / body %d / vehicle %d / chamber %d / beacon %d',
    '  · 只找：%s': '  · only: %s',
    '雷达 ESP：等待进入存档 / 采样中…': 'Radar ESP: waiting for a save / sampling…',
    '说明：开启后屏幕会叠加半透明指引线 + 圆点 + 名称 + 距离（资源用真实名称，如 石墨 / 石英）；屏幕右侧还有「最近目标」侧栏列表（最近 12 个，按距离排序）。\n屏幕内物品直接连线到准星；屏幕外/身后的物品在屏幕边缘用彩色圆点 + 小箭头提示方向（每个方向只显示最近的一个）。\n类别：资源矿(绿) / 研究物(青) / 尸体·背包(橙) / 载具(粉) / 研究仓(黄) / 信标(红)。勾「只找指定资源」后，资源类只显示所选的那种（其它类别照常）。\n上方列表和画面里的目标对应，双击其中一行（或选中后点按钮）就能直接传送过去；默认显示 1500 米内最近 60 个目标，关闭雷达即隐藏叠加层并停止采样。':
        'Notes: once enabled, translucent guide lines + dots + names + distances are drawn over the screen (resources use real names such as Graphite / Quartz); a “nearest targets” sidebar lists the 12 closest items by distance.\nOn-screen items get a line to the crosshair; off-screen items behind you show a coloured dot + arrow at the screen edge (only the closest one per direction).\nCategories: resources (green) / research (cyan) / bodies·packs (orange) / vehicles (pink) / research chambers (yellow) / beacons (red). With “only find” ticked, resources show just the selected type (other categories unaffected).\nThe list above matches the targets on screen; double-click a row (or select and press the button) to teleport there; by default the closest 60 targets within 1500 m are shown, and turning the radar off hides the overlay and stops sampling.',

    # ---- 设置页
    '设置': 'Settings',
    '自定义热键（点输入框后按下新的组合键；清空 = 不注册）':
        'Custom hotkeys (click a field and press the new combo; empty = not registered)',
    '✓ 应用热键': '✓ Apply hotkeys',
    '恢复默认热键': 'Reset to defaults',
    '其它': 'Other',
    '记住上次的勾选 / 滑块 / 热键 / 自动备份开关（保存到同目录 astro_config.json，下次打开自动恢复）':
        'Remember ticks / sliders / hotkeys (astro_config.json)',
    '提示：热键是全局的（游戏在前台也能按）；如果某个组合键被其它软件占用会注册失败，换一个即可。':
        'Tip: hotkeys are global (they work while the game is focused); if a combo is taken by another app it fails to register — pick another one.',
    '切换 无敌': 'Toggle god mode',
    '切换 无限氧气': 'Toggle infinite oxygen',
    '切换 无限能量': 'Toggle infinite power',
    '切换 背包免费秒造': 'Toggle free backpack crafting',
    '切换 全部打印机': 'Toggle all printers',
    '切换 无限燃料': 'Toggle infinite fuel',
    '传送回保存点': 'Teleport to saved point',
    '一键回基地': 'Back to base',
    '吸取附近资源': 'Vacuum nearby resources',
    '显示/隐藏本窗口': 'Show / hide this window',
    '界面语言（Language）': 'Language',

    # ---- 底部按钮
    '⚡ 一键轻松预设': '⚡ Easy preset',
    '全部还原（关闭所有修改）': 'Restore everything (turn off all cheats)',
    '退出': 'Quit',
    '✔ 已关闭并还原所有修改': '✔ Closed and restored every modification',
    '正在还原…': 'Restoring…',
    '✔ 已应用「轻松预设」：无敌/无限氧/无限电/无摔伤/背包免费秒造/全打印机/无限燃料/无视硬度/关风暴/自动回填/解锁图纸 + 超级跳3× / 移速2× / 灯光2× / 挖掘2× / 范围2× + 机器秒完成 / 研究10× / 太阳能5× / 风力最大 / 喷气推力3×':
        '✔ Easy preset applied: god / infinite O2 / infinite power / no fall damage / free backpack crafting / all printers / infinite fuel / ignore hardness / no storms / auto-refill / all blueprints + super jump 3× / speed 2× / light 2× / dig 2× / range 2× + instant machines / research 10× / solar 5× / max wind / jetpack thrust 3×',

    # ---- 各功能的状态提示
    '（脚边）': ' (at your feet)',
    '✔ 已补满 %d 个资源格': '✔ Refilled %d resource slots',
    '没有可补满的资源格（先往背包里放点资源）': 'No resource slots to refill (put some resources in your backpack first)',
    '✔ 已保存坐标 (%.0f, %.0f, %.0f)': '✔ Position saved (%.0f, %.0f, %.0f)',
    '✔ 已记录书签「%s」 (%.0f, %.0f, %.0f)': '✔ Bookmark “%s” saved (%.0f, %.0f, %.0f)',
    '读取坐标失败': 'Failed to read position',
    '✔ 已读取当前位置': '✔ Current position loaded',
    '还没保存坐标，先点“保存位置”': 'No saved position yet — click “Save position” first',
    '你正坐在座椅/载具里，请先起身（按 E）再传送':
        'You are sitting in a seat / vehicle — get up first (press E), then teleport',
    '你正坐在座椅/载具里，请先起身（按 E）再上升':
        'You are sitting in a seat / vehicle — get up first (press E), then ascend',
    '✔ 正在传送回保存点…（可点“回到传送前”返回）':
        '✔ Teleporting back to the saved point… (use “Back to before teleport” to undo)',
    '还没有“传送前”记录：先传送一次（书签/保存点/自定义坐标）再来':
        'No “before teleport” record yet: teleport once (bookmark / saved point / custom coords) first',
    '✔ 已回到传送前的位置 (%.0f, %.0f, %.0f)': '✔ Back to the pre-teleport position (%.0f, %.0f, %.0f)',
    '传送失败': 'Teleport failed',
    '✔ 已记录书签': '✔ Bookmark saved',
    '✔ 已向上飞 30 米': '✔ Flew up 30 m',
    '上升失败': 'Ascend failed',
    '✔ 已传送到 (%.0f, %.0f, %.0f)（可点“回到传送前”返回）':
        '✔ Teleported to (%.0f, %.0f, %.0f) (use “Back to before teleport” to undo)',
    '没找到已加载的庇护所（Shelter）': 'No loaded shelter found',
    '✔ 已回到最近的庇护所（%s）旁的空地（自动落地，不掉血），可点「↩ 回到传送前」撤回':
        '✔ Back on open ground beside the nearest shelter (%s) (auto-landed, no damage); use “↩ Back to before teleport” to undo',
    '你正坐在座椅/载具里：先起身（按 E / F）再吸取，不然东西会塞进载具里':
        'You are sitting in a seat / vehicle: get up first (press E / F) before vacuuming, otherwise items end up inside the vehicle',
    '资源矿': 'Resources',
    '研究物': 'Research items',
    '尸体/遗失背包': 'Bodies / lost packs',
    '尸体/背包': 'Bodies/packs',
    '目标': 'Targets',
    '（%d 个没搬动）': ' (%d could not be moved)',
    '✔ 已把 %d 个%s搬到脚前%s，走近按 E 捡起':
        '✔ Moved %d %s to your feet%s — walk over and press E to pick up',
    '半径 %.0f 米内没有可吸取的%s': 'No %s to vacuum within %.0f m',
    '读取背包失败（请先进入存档）': 'Failed to read the backpack (enter a save first)',
    '（%s）': ' (%s)',
    '、': ', ',
    '背包资源格：已用 %d / %d %s': 'Backpack resource slots: %d / %d used %s',
    '读取任务状态失败（请先进入存档）': 'Failed to read mission status (enter a save first)',
    '当前活跃任务 %d 个 / 已完成 %d 个%s': 'Active missions %d / completed %d%s',
    '（如：%s）': ' (e.g. %s)',
    '出错 %s': 'Error %s',
    '正在吸取附近（%s）…': 'Vacuuming nearby (%s)…',
    '正在找最近的庇护所…': 'Looking for the nearest shelter…',
    '正在读取任务状态…': 'Reading mission status…',
    '正在逐个完成任务…（任务多时需要十几秒，请稍等）':
        'Completing missions one by one… (this can take 10+ seconds, please wait)',
    '正在读取背包…': 'Reading the backpack…',
    '正在清空背包（丢到脚边）…': 'Emptying the backpack (dropping at your feet)…',
    '正在销毁背包物品…': 'Destroying backpack items…',
    '正在拉满土壤…': 'Filling the soil canister…',
    '传送中…': 'Teleporting…',
    '上升中…': 'Ascending…',
    '补满中…': 'Refilling…',

    # ---- 存档备份
    '✘ 没找到存档目录：': '✘ Save folder not found: ',
    '✘ 找不到桌面目录': '✘ Desktop folder not found',
    'Astroneer_存档备份_': 'Astroneer_SaveBackup_',
    'Astroneer_存档备份_%s_%d': 'Astroneer_SaveBackup_%s_%d',
    '✔ [自动备份] ': '✔ [Auto-backup] ',
    '已备份到桌面「%s」（%d 个文件，%.1f MB）': 'Backed up to Desktop “%s” (%d files, %.1f MB)',
    '，%d 个文件被占用未复制': ', %d files were locked and skipped',
    '；旧备份未改动': '; older backups untouched',
    '✘ 备份失败：%s': '✘ Backup failed: %s',
    '✘ 坐标没填对：X / Y / Z 都要填数字（可先点“读取当前”自动填入）':
        '✘ Bad coordinates: X / Y / Z must be numbers (use “Read current” to fill them in)',

    # ---- 热键提示
    '✔ 已应用热键：成功注册 %d 个（若少于设置的数量，可能是组合键被占用）':
        '✔ Hotkeys applied: %d registered (fewer than configured means a combo is already taken)',
    '✔ 已恢复默认热键（成功注册 %d 个）': '✔ Default hotkeys restored (%d registered)',

    # ---- 状态 HUD
    '状态 HUD': 'Status HUD',
    '坐标  X %.0f  Y %.0f  Z %.0f': 'Pos  X %.0f  Y %.0f  Z %.0f',
    '坐标  ——（等待进入存档）': 'Pos  —— (waiting for a save)',
    '%.1f 米': '%.1f m',
    '%.1f 米/秒': '%.1f m/s',
    '高度  %s    速度  %s': 'Alt  %s    Speed  %s',
    '高度  ——    速度  ——': 'Alt  ——    Speed  ——',
    '氧气  %s  %d%%': 'O2  %s  %d%%',
    '氧气  ——': 'O2  ——',
    '电量  %s  %d%%': 'Power  %s  %d%%',
    '电量  ——': 'Power  ——',
    '生命  %s  %d%%': 'Health  %s  %d%%',
    '生命  ——': 'Health  ——',

    # ============================================================ astro_extra.py
    '没找到地形工具（先把地形工具拿在手上）': 'Terrain tool not found (hold the terrain tool first)',
    '读取土壤字段失败：%s': 'Failed to read soil field: %s',
    '写入土壤字段失败：%s': 'Failed to write soil field: %s',
    '✔ 土壤已拉满（%.0f / %.0f）': '✔ Soil filled (%.0f / %.0f)',
    '找不到任务管理器（请先进入存档）': 'Mission manager not found (enter a save first)',
    '读取任务列表失败（游戏版本可能变了）': 'Failed to read the mission list (the game version may have changed)',
    '内部错误：spawner 为空': 'Internal error: spawner is None',
    '挂钩失败：%s': 'Hook failed: %s',
    '找不到任务完成函数 AuthorityCompleteMission': 'Mission function AuthorityCompleteMission not found',
    '没有可完成的任务（活跃 %d / 已完成 %d）': 'No missions to complete (active %d / completed %d)',
    '；还剩 %d 个活跃任务（可能没激活完整 / 稍后再点一次）':
        '; %d active missions left (they may not be fully activated / try again later)',
    '✔ 已完成 %d 个任务（活跃 %d→%d，已完成 %d→%d，用时 %.1f 秒）%s':
        '✔ Completed %d missions (active %d→%d, completed %d→%d, %.1f s)%s',
    '没找到背包（请先进入存档）': 'Backpack not found (enter a save first)',
    '找不到背包格子函数（游戏版本可能变了）': 'Backpack slot function not found (the game version may have changed)',
    '背包里没有可清出的物品（8 个资源格都是空的）': 'Nothing to clear in the backpack (all 8 resource slots are empty)',
    '（%d 个没成功）': ' (%d failed)',
    '✔ 已把背包里 %d 个物品丢到脚边%s': '✔ Dropped %d backpack items at your feet%s',
    '✔ 已销毁背包里 %d 个物品%s': '✔ Destroyed %d backpack items%s',

    # ============================================================ astro_cheats.py
    '还原时出错:': 'Error while restoring: ',
    '没找到 Astro-Win64-Shipping 进程': 'Astro-Win64-Shipping process not found',
    '看不懂的参数:': 'Unknown argument: ',
    '没进入存档，或找不到 World/Pawn': 'Not in a save, or World/Pawn not found',
    '已连接。启用：': 'Connected. Enabled: ',
    '(无)': '(none)',
    '\n停止，还原默认值…': '\nStopping, restoring defaults…',
    '完成': 'Done',

    # ============================================================ astro_spawn.py
    '找不到 PlayerController': 'PlayerController not found',
    '找不到 SpawnActorAndAttemptPackage 函数': 'SpawnActorAndAttemptPackage function not found',
    'PlayerController 虚表读取失败': 'Failed to read the PlayerController vtable',
    'ProcessEvent / Tick 地址校验失败（游戏版本可能变了）':
        'ProcessEvent / Tick address check failed (the game version may have changed)',
    'ProcessEvent / Tick 地址无效': 'ProcessEvent / Tick address invalid',
    '虚表拷贝不完整': 'Vtable copy incomplete',
    '游戏进程内申请内存失败 (%d)': 'Failed to allocate memory in the game process (%d)',
    '调度代码写入失败': 'Failed to write the dispatcher code',
    '虚表指针替换失败': 'Failed to swap the vtable pointer',
    '找不到 K2_SetActorLocation': 'K2_SetActorLocation not found',
    '游戏线程没响应': 'The game thread did not respond',
    '游戏线程没响应（可能停在菜单或暂停了）': 'The game thread did not respond (maybe paused or in a menu)',
    '引擎返回失败': 'The engine returned a failure',
    '物品类指针为空': 'Item class pointer is null',
    '参数写入失败': 'Failed to write the arguments',
    '已在面前生成 %d 个': 'Spawned %d in front of you',
    '已在面前生成': 'Spawned in front of you',
    '找不到类 %s（可能名字不对）': 'Class %s not found (wrong name?)',
    '没进入存档': 'Not in a save',
    '结果:': 'Result:',
    '耗时 %.1fs': 'took %.1fs',
    '已还原虚表': 'Vtable restored',

    # ---- 物品目录（中文名 → 英文名，供下拉框显示）
    '资源 / 精炼物': 'Resources / Refined',
    '装备 / 探索': 'Gear / Exploration',
    '地形工具改装': 'Terrain Tool Mods',
    '电力 / 电池': 'Power / Batteries',
    '储存 / 罐': 'Storage / Canisters',
    '机器 / 自动化': 'Machines / Automation',
    '载具 / 火箭': 'Vehicles / Rockets',
    '化合物': 'Compound',
    '树脂': 'Resin',
    '有机物': 'Organic',
    '粘土': 'Clay',
    '石英': 'Quartz',
    '石墨': 'Graphite',
    '铵': 'Ammonium',
    '红土': 'Laterite',
    '孔雀石': 'Malachite',
    '闪锌矿': 'Sphalerite',
    '黑钨矿': 'Wolframite',
    '赤铁矿': 'Hematite',
    '钛铁矿': 'Titanite',
    '锂': 'Lithium',
    ' Astronium（稀有矿石）': ' Astronium (rare ore)',
    'EXO 芯片': 'EXO Chip',
    '碳': 'Carbon',
    '陶瓷': 'Ceramic',
    '玻璃': 'Glass',
    '铝': 'Aluminum',
    '铜': 'Copper',
    '锌': 'Zinc',
    '钨': 'Tungsten',
    '铁': 'Iron',
    '钛': 'Titanium',
    '塑料': 'Plastic',
    '橡胶': 'Rubber',
    '铝合金': 'Aluminum Alloy',
    '碳化钨': 'Tungsten Carbide',
    '硅胶': 'Silicone',
    '爆炸粉末': 'Explosive Powder',
    '钢': 'Steel',
    '钛合金': 'Titanium Alloy',
    '石墨烯': 'Graphene',
    '钻石': 'Diamond',
    '纳米碳合金': 'Nanocarbon Alloy',
    '肼燃料': 'Hydrazine',
    '氢气': 'Hydrogen',
    '氮气': 'Nitrogen',
    '氩气': 'Argon',
    '甲烷': 'Methane',
    '硫': 'Sulfur',
    '氦气': 'Helium',
    '便携式制氧机': 'Portable Oxygenator',
    '肼喷气背包': 'Hydrazine Jetpack',
    '系绳捆': 'Tether Bundle',
    '氧气罐': 'Oxygen Tank',
    '工作灯': 'Worklight',
    '打包机': 'Packager',
    '炸药': 'Dynamite',
    '信标': 'Beacon',
    '跳跃推进器': 'Jump Jet',
    '钻头改装 3': 'Drill Mod 3',
    '加速改装': 'Boost Mod',
    '加宽改装': 'Wide Mod',
    '对齐改装': 'Alignment Mod',
    '抑制改装': 'Inhibitor Mod',
    'QT-RTG 小型无限电源': 'QT-RTG',
    'RTG 中型无限电源': 'RTG',
    '小型电池': 'Small Battery',
    '中型电池': 'Medium Battery',
    '大型电池': 'Large Battery',
    '大型太阳能阵列': 'Large Solar Array',
    '大型风力涡轮机': 'Large Wind Turbine',
    '中型储存筒仓（24格）': 'Medium Silo (24 slots)',
    '大型储存筒仓B（12个T2格）': 'Large Silo B (12 T2 slots)',
    '中型资源罐（32）': 'Medium Resource Canister (32)',
    '大型资源罐（400）': 'Large Resource Canister (400)',
    '中型气体罐': 'Medium Gas Canister',
    '大型气体罐': 'Large Gas Canister',
    '自动机械臂': 'Auto Arm',
    '自动提取器': 'Auto Extractor',
    '熔炼炉': 'Smelting Furnace',
    '化学实验室': 'Chemistry Lab',
    '大气冷凝器': 'Atmospheric Condenser',
    '土壤离心机': 'Soil Centrifuge',
    '研究仓': 'Research Chamber',
    '交易平台': 'Trade Platform',
    '野外庇护所': 'Field Shelter',
    '大型打印机': 'Large Printer',
    'VTOL 垂直起降飞行器': 'VTOL',
    '肼推进器': 'Hydrazine Thruster',
    '载具钻头 3 级': 'Drill Head 3',
    '铺路机': 'Paver',
    '轨道引擎': 'Rail Engine',

    # ============================================================ astro_radar.py
    '资源': 'Resources',
    '尸体': 'Body',
    '载具': 'Vehicle',
    '超大探测车': 'XL rover',
    '探测车': 'Rover',
    '拖车': 'Trailer',
    'VTOL 飞行器': 'VTOL',
    '小型穿梭机': 'Small shuttle',
    '中型穿梭机': 'Medium shuttle',
    '信标（便携）': 'Beacon (portable)',
    '基地信标': 'Home beacon',
    '穿梭机信标': 'Shuttle beacon',
    '任务信标': 'Mission beacon',
    '剧情信标': 'Story beacon',
    '伙伴信标': 'Buddy beacon',
    '尸体信标': 'Corpse beacon',
    '遗失背包': 'Lost pack',
    '信标 ': 'Beacon ',
}
