# Astroneer 修改器（Python · PyQt5 · 单文件 exe）

**简体中文** | **[English](README.en.md)**

一个自制的《异星探险家》(Astroneer) 单机修改器：不靠"搜屏幕数字"，而是直接读取 **Unreal Engine 4 运行时反射数据**（GNames / GWorld / 属性表）来改属性、调用游戏自己的 UFunction（刷物品、吸取、完成任务）。

界面是 PyQt5 深蓝主题，6 个标签页，**中英双语（顶部下拉切换）**，一键打包成单文件 exe（`PyInstaller --onefile`），双击即用。

> **适用版本**：Astroneer `1.47.12.0`（Steam / Windows x64，UE4）。仅限**单人存档 / 房主**使用，多人客户端无效。
> **平台**：Windows 10 / 11 64 位。

![作弊页](docs/screenshot-1-cheats.png)

---

## 功能一览

### ① 作弊（开关勾选立刻生效，取消自动还原）

| 开关 | 作用 |
|---|---|
| 无敌（无限生命） | `bInvincible` + 生命回满 |
| 无限氧气 | 氧气不消耗 + `bFreeOxygen` |
| 无限能量 | 电池/变形枪/滑板电源不消耗 |
| 无摔落伤害 | 摔落伤害阈值拉满 |
| 免费 + 秒造物品（背包打印机） | 背包打印机零材料、瞬间完成 |
| 全部打印机免费 + 秒造（基地机器） | 基地里所有打印机免资源、免电、秒完成 |
| 无限燃料（喷气背包 / 推进器 / 载具） | `FuelConsumerComponent` 消耗清零 + 补满燃料格 |
| 无视地形硬度 | 变形枪无视土壤硬度，硬土/岩石随便挖 |
| 永久白天（锁太阳） | 冻结昼夜循环（夜晚先拨到正午） |
| 关闭风暴 | 关掉星球上的风暴 |
| 自动回氧/回电（低于 35% 补满） | 低于阈值自动补满 |
| 解锁全部图纸（研究目录） | 所有已知物品直接变成已解锁 |
| 自由飞行 | 全向跟随镜头：W/S 沿镜头方向飞、A/D 平移、空格升 / Ctrl 降、松手悬停；速度 = 800 ×「超级速度」倍率；取消勾选时自动开启「落地保护」不掉血 |

数值滑块（先勾「启用」再拖滑块，倍率均可到 **20×**）：

- 超级跳 1~20× ｜ 超级速度 1~20× ｜ 低重力 0.05~2× ｜ 游戏速度（时间加速）1~20× ｜ 灯光 1~20×
- 挖掘强度 / 笔刷大小 / 作用范围 1~20× ｜ 氧气消耗 0.05~1.0×
- 锁定研究字节为任意数值（低于该数自动补满）

### ② 强化

- 生产机器免电 + 秒完成（熔炉 / 化学实验室 / 大气冷凝器 / 土壤离心机 / 研究仓）
- 研究提速倍率 1~20× ｜ 太阳光强度倍率 1~20× ｜ 风力强制最大 ｜ 喷气背包推力倍率 1~20× ｜ 载具速度倍率 1~20×
- 创造模式总开关

![强化页](docs/screenshot-2-boost.png)

### ③ 刷物品

- 分类 + 物品下拉搜索、数量 1~50、打包成箱、生成在角色面前 / 脚边（按 E 拾取）
- 收藏夹（★ 收藏 / 生成收藏 / 移除收藏）
- 快捷按钮：系绳 / 制氧机 / 肼燃料 / 化合物；载具快捷：拖拉机 / 大型探测车 / 大型穿梭机 / 悬浮滑板

![刷物品页](docs/screenshot-3-spawn.png)

### ④ 工具

- 保存位置 / 传送回去 / 回到传送前 / 向上飞 30 米 / 回基地（落在庇护所旁室外空地）/ 自定义坐标传送
- 多坐标书签（双击书签直接传送）
- 吸取附近（半径 5~200 米，下拉筛选：资源矿 / 研究物 / 尸体·背包 / 全部）
- 土壤拉满 ｜ 一键补满资源 ｜ 一键备份当前存档到桌面（只新建不覆盖）+ 存档变化自动备份
- 任务 / 背包：查看任务状态、🏁 一键完成全部任务、查看背包、清空背包（丢到脚边 / 直接销毁）
- 状态 HUD：屏幕左上角显示 坐标 / 高度 / 速度 / 氧气 / 电量 / 生命

![工具页](docs/screenshot-4-tools.png)

### ⑤ 雷达（全屏透明 ESP 叠加层，只读不改数据）

- 6 类目标：资源矿（绿）/ 研究物（青）/ 尸体·背包（橙）/ 载具（粉）/ 研究仓（黄）/ 信标（红）
- 距离 50~5000 米可调，只找指定资源，画面右侧「最近目标」侧栏，目标列表双击直接传送

![雷达页](docs/screenshot-5-radar.png)

### ⑥ 设置

- 12 个动作的自定义全局热键（默认 Alt+1~9 / Alt+G / Alt+V / Alt+0）
- 记住上次的勾选 / 滑块 / 热键 / 自动备份开关（保存到同目录 `astro_config.json`）
- **界面语言**：窗口右上角下拉框切换「中文 / English」，写进 `astro_config.json` 的 `lang` 字段并自动重启生效

![设置页](docs/screenshot-6-settings.png)

**英文界面（v2.7）**：同一个 exe，语言下拉选 English 即可（按 Esc 之外的布局完全一致，窗口在英文下略宽 60px 以容纳长文案）：

![English UI - Cheats](docs/screenshot-en-1-cheats.png)
![English UI - Tools](docs/screenshot-en-4-tools.png)

> 底部还有「⚡ 一键轻松预设」（一套平衡配置）与「全部还原（关闭所有修改）」。

---

## 快速开始

### 方式 A：直接用打包好的 exe

> 下载：[Releases · gh59km/Astroneer-Trainer-Py](https://github.com/gh59km/Astroneer-Trainer-Py/releases)（附件 `AstroneerTrainer-v2.7.exe`，与 `Astroneer修改器.exe` 是同一个程序）。

1. 启动游戏并进入存档；
2. 双击 `Astroneer修改器.exe`（会请求管理员权限 —— 修改器需要打开游戏进程）；
3. 窗口左上角显示「已连接（PID xxx）· 已进入存档」后即可勾选功能；
4. 用完点「全部还原」或「退出」，修改器会自动把改过的属性恢复默认。

### 方式 B：从源码运行

```powershell
# 需要 Python 3.9+（64 位）与 Windows 10/11
pip install -r requirements.txt
python astro_gui.py
```

> 从源码运行时同样建议用**管理员身份**打开终端；否则可能打不开游戏进程。

### 自己打包成单文件 exe

```powershell
pip install -r requirements.txt pyinstaller
build.bat        # 直接双击也可以
```

等价于：

```powershell
python -m PyInstaller --noconfirm --clean --onefile --noconsole --uac-admin `
  --icon "$PWD\astro.ico" --name "AstroneerTrainer" `
  --distpath dist --workpath build --specpath build astro_gui.py
```

打包结果在 `dist\AstroneerTrainer.exe`（发布时可以自行改名为 `Astroneer修改器.exe`，功能不受文件名影响）。

---

## 项目结构

```
astro_gui.py       主程序：PyQt5 图形界面 + 后台 CheatWorker 线程（连接/轮询/应用/还原）
astro_cheats.py    UE4 反射核心：GNames / GWorld / 属性表读写 + 各作弊开关的 apply/restore
astro_extra.py     扩展功能：永久白天、关风暴、解锁图纸、无视硬度、喷气燃料、机器免电秒造、
                   研究/太阳/风/推力/载具倍率、自由飞行、传送、吸取、任务、背包、HUD 等
astro_spawn.py     刷物品：ProcessEvent 调用 UFunction 生成物品（Tick 桩 / 虚表挂钩 + CDO 自愈）
astro_radar.py     雷达 ESP 采样线程（只读）
astro_reflect.py   UE4 反射解析底层（FName / UStruct 属性表遍历）
astro_i18n.py      多语言模块（v2.7）：中→英词典 + t() 查表 + 语言保存 / 重启
README.en.md       英文版 README（与中文版一键互切）
astro_mem_tool.py  早期"按数值扫描"原型（留作参考，主程序不再依赖）
astro_tool.py      命令行小工具（查看状态 / 设置研究字节）
astro.ico          应用图标
docs/              使用说明.txt（历代原始记录）、界面截图
CHANGELOG.md       更新日志（v0.1 → v2.7 全部版本整理）
build.bat          一键打包脚本
设置字节数.bat / 一键全功能.bat   命令行快捷脚本（需要 Python）
```

程序运行时会在**程序同目录**生成/读取：`astro_config.json`（记住设置与界面语言 `lang`）、`astro_favorites.json`（刷物品收藏）、`astro_bookmarks.json`（坐标书签）。

---

## 技术原理（简述）

1. **反射定位对象，而不是扫描数值**
   - `模块基址 + 0x0660E1C0 → GNames`（FName 池，读类名/属性名）
   - `模块基址 + 0x06791A18 → GWorld` → `World.OwningGameInstance → LocalPlayers[0] → PlayerController → Pawn`
   - `World.UStruct` 属性表按名字找字段，如 `OxygenLevel`、`Health`、`Gravity`、`MaxSpeed`、`TotalSedimentAvailable`、`bInvincible` 等
   - 偏移常量来自开源项目 [TheDarkGuardian/Astroneer-Trainer](https://github.com/TheDarkGuardian/Astroneer-Trainer)（MIT），在 `1.47.12.0` 上重新校验过
2. **调用游戏自己的函数**
   - 刷物品：`PlayController.SpawnActorAndAttemptPackage`（UFunction）
   - 吸取 / 传送：`Actor.K2_SetActorLocation`（引擎会同步变换 + 通知渲染 + 处理碰撞）
   - 一键完成任务：`AstroMissionsManager.AuthorityCompleteMission`（正常完成任务走的同一套流程）
   - 清空背包：`SlotsComponent.ReleaseItem` / `DestroySlotItem` / `GetSlotItem`
   - UFunction 调用通过给对象换一张"桩虚表"（Tick 桩）在游戏线程执行 `ProcessEvent`；异常退出残留的桩虚表会从 CDO 自动恢复
3. **自由飞行**：读相机 POV 取 fwd/right，读 `CurrentGravity` 取 up；按相机方向平移位置并把 `Velocity` 清零，因此不依赖把重力改成 0，镜头不会侧翻
4. **还原**：每个开关在 `apply` 前记录原值，`restore` 时写回；点「全部还原 / 退出 / 关窗口」都会走还原流程

更详细的历代变更与实测记录见 [`CHANGELOG.md`](CHANGELOG.md)（整理版）与 [`docs/使用说明.txt`](docs/使用说明.txt)（原始记录）。

---

## 更新日志

完整更新日志（v0.1 → v2.7，含每个版本的新增功能、修复与实测数据）请见 **[CHANGELOG.md](CHANGELOG.md)**。摘要：

| 版本 | 主要内容 |
|---|---|
| v0.1 | 内存扫描原型（按数值搜内存，找不准，留作参考） |
| v0.2 | UE4 反射版命令行：GNames / GWorld / 属性表，读写研究字节、氧气、生命 |
| v0.3 | 命令行全功能 `astro_cheats.py`：无敌 / 氧气 / 能量 / 无摔落 / 秒造 / 地形 / 倍率 / 锁字节 |
| v1.0 | PyQt5 图形界面 + 刷物品（单文件 exe） |
| v1.1 | 倍率上限全部提到 20× |
| v2.0 | 全部打印机秒造 / 喷气燃料 / 无视硬度 / 地形三滑块 / 快捷生成 / 保存与传送 / 一键补满 |
| v2.2 | 永久白天 / 关风暴 / 自动回氧回电 / 解锁图纸 / 载具快捷 / 雷达 ESP / 性能优化 |
| v2.3 | 强化页 / 一键轻松预设 / 收藏夹 / 多坐标书签 / 一键备份 / 状态 HUD / 雷达增强 |
| v2.4 | 设置页 / 自定义热键 / 记住设置 / 自由飞行（初版）/ 载具速度 / 回基地 / 吸取 / 土壤拉满 / 界面美化 |
| v2.5 | 修复吸取无效（改用 `K2_SetActorLocation`）、修复自由飞行视角侧翻 |
| v2.6 | 全向自由飞行 + 落地保护 / 回基地新落点 / 吸取筛选 / 一键完成任务 / 背包查看与清空 / HUD 高度速度 / 挂钩自愈 |
| v2.7 | **中英双语界面**：顶部语言下拉（中文 / English）即时切换（重启生效），约 330 条界面文案与全部物品名/雷达类别名英化；英文下窗口加宽避免截断 |

---

## AI 辅助声明

本项目的代码、界面与文档是 **AI 辅助创作** 的成果：

- 功能方向、需求取舍由项目维护者（用户）提出并决定，并在游戏内实机测试验证；
- 代码编写、调试、界面设计、文档撰写由 AI（豆包 / Doubao）在维护者指导下完成；
- 因此项目中的代码与文档可能存在错误或疏漏，欢迎提 Issue / PR 指正。

---

## 已知限制与注意事项

- **仅单人存档 / 房主有效**；多人模式下客户端无效。
- **游戏版本更新后失效**：GNames / GWorld 等 RVA 会变，需要重新校验并更新 `astro_cheats.py` / `astro_extra.py` 里的常量。
- 修改写入的是**内存**；游戏内存档时才会写进存档。想反悔请提前用「一键备份当前存档」。
- 请点「全部还原 / 退出」**正常关闭**修改器，不要用任务管理器强杀：强杀会让已改的值留在游戏里（下次挂钩虽会自动从 CDO 修复，但被改的属性不会自动还原）。
- 坐在庇护所 / 载具座位上时位置跟随座位，传送类功能需先按 E 起身。
- 状态 HUD 没有 FPS（游戏里找不到可靠帧率来源），显示的是 坐标 / 高度 / 速度 / 氧气 / 电量 / 生命。
- 「清空背包（直接销毁）」不可恢复，界面会先弹确认框。
- 刷物品 / 一完成任务 / 解锁图纸会**改变游戏进度**，请自行斟酌。

---

## 免责声明

本项目仅供**单人游戏学习、研究与娱乐**使用，仅对本地进程内存做读写，不修改游戏文件、不联网、不提供任何多人作弊功能。

请勿将本工具用于多人联机或任何影响他人游戏体验的场景；因使用本工具导致的存档损坏、进度异常、账号问题等由使用者自行承担。若你所在地区或平台对此类工具有限制，请自行遵守。

Astroneer 是 System Era Softworks 的商标与版权作品，本项目与官方无关。

## 致谢

- [TheDarkGuardian/Astroneer-Trainer](https://github.com/TheDarkGuardian/Astroneer-Trainer)（MIT）：UE4 反射思路与 1.47.12.0 的偏移常量参考。
- PyQt5 / PyInstaller：界面与单文件打包。

## 贡献

欢迎提 Issue / PR：新功能、版本适配、界面改进都可以。提交代码前请确认在你的游戏版本上实测过，并在 PR 描述里写清测试环境（游戏版本 / Windows 版本 / Python 版本）。

## License

[MIT](LICENSE)