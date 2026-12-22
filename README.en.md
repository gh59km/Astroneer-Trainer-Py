# Astroneer Trainer (Python · PyQt5 · single-file exe)

**简体中文** | **English**

A self-made single-player trainer for *Astroneer*: instead of hunting for numbers on screen, it reads **Unreal Engine 4 runtime reflection data** (GNames / GWorld / property tables) to edit attributes and calls the game's own UFunctions (item spawning, vacuum, mission completion).

The UI is a PyQt5 dark-blue theme with 6 tabs, **bilingual Chinese / English (switchable from the top-right dropdown)**, and builds into a single-file exe (`PyInstaller --onefile`) — double-click and go.

> **Game version**: Astroneer `1.47.12.0` (Steam / Windows x64, UE4). **Single-player saves / host only** — does nothing for multiplayer clients.
> **Platform**: Windows 10 / 11 64-bit.

![Cheats tab](docs/screenshot-en-1-cheats.png)

---

## Features

### ① Cheats (tick to apply instantly, untick to restore)

| Switch | Effect |
|---|---|
| God mode (infinite health) | `bInvincible` + full health |
| Infinite oxygen | No oxygen drain + `bFreeOxygen` |
| Infinite power | Batteries / terrain tool / hoverboard never drain |
| No fall damage | Fall-damage threshold maxed out |
| Free + instant crafting (backpack printer) | Backpack printer costs nothing and finishes instantly |
| All printers free + instant (base machines) | Every base printer needs no resources or power and finishes instantly |
| Infinite fuel (jetpack / thrusters / vehicles) | Zeroes `FuelConsumerComponent` drain + refills fuel slots |
| Ignore terrain hardness | Terrain tool digs through anything, including hard soil / rock |
| Permanent daytime (freeze the sun) | Freezes the day-night cycle (jumps to noon first if it's night) |
| Disable storms | Stops storms on the planet |
| Auto-refill O2 / power (below 35%) | Refills automatically when below the threshold |
| Unlock all blueprints (catalog) | Every known item becomes unlocked |
| Free flight | Omnidirectional, camera-relative: W/S flies along the camera, A/D strafes, Space up / Ctrl down, release to hover; speed = 800 × the "Super speed" multiplier; unticking it automatically enables landing protection so you don't get hurt |

Multiplier sliders (tick "Enable" first, then drag; all can go up to **20×**):

- Super jump 1–20× ｜ Super speed 1–20× ｜ Low gravity 0.05–2× ｜ Game speed (time acceleration) 1–20× ｜ Light intensity 1–20×
- Dig strength / Brush size / Tool range 1–20× ｜ Oxygen use 0.05–1.0×
- Lock research bytes to any value (auto-refilled when below)

### ② Boosts

- Production machines need no power + finish instantly (furnace / chemistry lab / atmospheric condenser / soil centrifuge / research chamber)
- Research speed 1–20× ｜ Sunlight strength 1–20× ｜ Force maximum wind ｜ Jetpack thrust 1–20× ｜ Vehicle speed 1–20×
- Creative mode master switch

![Boosts tab](docs/screenshot-en-2-boost.png)

### ③ Spawn

- Category + item dropdown search, count 1–50, packaged, spawn in front of the character / at your feet (press E to pick up)
- Favourites (☆ Fav / Spawn fav / Del fav)
- Quick buttons: Tether / Oxygenator / Hydrazine / Compound; vehicles: Tractor / Large rover / Large shuttle / Hoverboard

![Spawn tab](docs/screenshot-en-3-spawn.png)

### ④ Tools

- Save position / Teleport back / Back to before teleport / Fly up 30 m / Back to base (open ground near the shelter) / Teleport to custom coordinates
- Multi-coordinate bookmarks (double-click to teleport)
- Vacuum nearby (radius 5–200 m, filter: resources / research items / bodies·packs / all)
- Refill soil ｜ Refill all resources ｜ One-click backup of the current save to Desktop (new folder only, never overwrites) + auto-backup when the save changes
- Missions / backpack: show mission status, 🏁 Complete all missions, show backpack, empty backpack (drop at feet / destroy)
- Status HUD: position / altitude / speed / oxygen / power / health in a translucent panel at the top-left

![Tools tab](docs/screenshot-en-4-tools.png)

### ⑤ Radar (full-screen transparent ESP overlay, read-only)

- 6 target types: resources (green) / research items (cyan) / bodies·packs (orange) / vehicles (pink) / research chambers (yellow) / beacons (red)
- Distance 50–5000 m, "only find" a specific resource, a "nearest targets" sidebar on the right, double-click a row in the list to teleport there

![Radar tab](docs/screenshot-en-5-radar.png)

### ⑥ Settings

- Custom global hotkeys for 12 actions (defaults: Alt+1~9 / Alt+G / Alt+V / Alt+0)
- Remember ticks / sliders / hotkeys / auto-backup (stored in `astro_config.json` next to the exe)
- **UI language**: top-right dropdown switches between 中文 and English; saved to the `lang` field in `astro_config.json` and the app restarts to apply

![Settings tab](docs/screenshot-en-6-settings.png)

> The bottom bar also has "⚡ Easy preset" (a balanced casual setup) and "Restore everything (turn off all cheats)".

---

## Quick start

### Option A: use the packaged exe

> Downloads: [Releases · gh59km/Astroneer-Trainer-Py](https://github.com/gh59km/Astroneer-Trainer-Py/releases) (asset `AstroneerTrainer-v2.7.exe` — the same program as `Astroneer修改器.exe`).

1. Start the game and load a save;
2. Double-click `Astroneer修改器.exe` (it asks for administrator rights — the trainer needs to open the game process);
3. Once the top-left shows "PID xxx · In save" (or "已连接 · 已进入存档"), tick whatever you want;
4. When done, click "Restore everything" or "Quit" — the trainer restores every value it changed.

### Option B: run from source

```powershell
# Python 3.9+ (64-bit) and Windows 10/11 required
pip install -r requirements.txt
python astro_gui.py
```

> When running from source, open the terminal **as administrator** as well; otherwise it may fail to open the game process.

### Build your own single-file exe

```powershell
pip install -r requirements.txt pyinstaller
build.bat        # or just double-click it
```

Equivalent to:

```powershell
python -m PyInstaller --noconfirm --clean --onefile --noconsole --uac-admin `
  --icon "$PWD\astro.ico" --name "AstroneerTrainer" `
  --distpath dist --workpath build --specpath build astro_gui.py
```

The result is `dist\AstroneerTrainer.exe` (rename it to `Astroneer修改器.exe` if you like; the filename doesn't matter).

---

## Project layout

```
astro_gui.py       Main app: PyQt5 UI + background CheatWorker thread (connect / poll / apply / restore)
astro_i18n.py      Localization (v2.7): zh→en dictionary + t() lookup + language save / restart
astro_cheats.py    UE4 reflection core: GNames / GWorld / property read-write + apply/restore per cheat
astro_extra.py     Extra features: permanent day, no storms, unlock blueprints, ignore hardness, jet fuel,
                   machine free/instant, research/sun/wind/thrust/vehicle multipliers, free flight, teleport,
                   vacuum, missions, backpack, HUD ...
astro_spawn.py     Item spawning: calls UFunction via ProcessEvent (Tick stub / vtable hook + CDO self-heal)
astro_radar.py     Radar ESP sampling thread (read-only)
astro_reflect.py   UE4 reflection primitives (FName / UStruct property table walking)
astro_mem_tool.py  Early "value scanning" prototype (kept for reference, not used by the main app)
astro_tool.py      Small CLI helper (show status / set research bytes)
astro.ico          Application icon
docs/              使用说明.txt (raw release notes, Chinese) and UI screenshots
CHANGELOG.md       Full changelog (v0.1 → v2.7, Chinese)
README.md          Chinese README (this file is the English version)
build.bat          One-click build script
```

At runtime the app creates/reads, **next to the exe**: `astro_config.json` (remembered settings + UI `lang`)、`astro_favorites.json` (spawn favourites)、`astro_bookmarks.json` (coordinate bookmarks)。

---

## How it works (brief)

1. **Find objects via reflection instead of scanning values**
   - `module base + 0x0660E1C0 → GNames` (FName pool: class / property names)
   - `module base + 0x06791A18 → GWorld` → `World.OwningGameInstance → LocalPlayers[0] → PlayerController → Pawn`
   - Walk `World.UStruct` property tables by name to find `OxygenLevel`, `Health`, `Gravity`, `MaxSpeed`, `TotalSedimentAvailable`, `bInvincible`, etc.
   - The offsets come from the open-source project [TheDarkGuardian/Astroneer-Trainer](https://github.com/TheDarkGuardian/Astroneer-Trainer) (MIT) and were re-verified on `1.47.12.0`.
2. **Call the game's own functions**
   - Spawn items: `PlayController.SpawnActorAndAttemptPackage` (UFunction)
   - Vacuum / teleport: `Actor.K2_SetActorLocation` (engine updates transform, rendering and collision)
   - Complete all missions: `AstroMissionsManager.AuthorityCompleteMission` (the same path a normal completion uses)
   - Empty backpack: `SlotsComponent.ReleaseItem` / `DestroySlotItem` / `GetSlotItem`
   - UFunctions are invoked on the game thread by swapping the object's vtable for a "Tick stub" and calling `ProcessEvent`; a stub left behind by an abnormal exit is healed automatically from the class default object (CDO).
3. **Free flight**: reads the camera POV for fwd/right and `CurrentGravity` for up; translates the position along camera axes and zeroes `Velocity`, so it does not depend on zeroing gravity and the camera never rolls.
4. **Restore**: every switch records the original value before `apply` and writes it back on `restore`; "Restore everything / Quit / close window" all run the restore path.

For the full history and test notes see [`CHANGELOG.md`](CHANGELOG.md) (Chinese) and [`docs/使用说明.txt`](docs/使用说明.txt).

---

## Version history

See **[CHANGELOG.md](CHANGELOG.md)** for the complete changelog (v0.1 → v2.7). Summary:

| Version | Highlights |
|---|---|
| v0.1 | Memory-scanning prototype (value search; unreliable, kept for reference) |
| v0.2 | UE4 reflection CLI: GNames / GWorld / property tables; read & write research bytes, oxygen, health |
| v0.3 | Full-feature CLI `astro_cheats.py`: god mode / oxygen / power / no fall damage / instant craft / terrain / multipliers / byte lock |
| v1.0 | PyQt5 GUI + item spawning (single-file exe) |
| v1.1 | All multiplier caps raised to 20× |
| v2.0 | All printers instant / jet fuel / ignore hardness / three terrain sliders / quick spawn / save & teleport / refill all |
| v2.2 | Permanent day / disable storms / auto-refill O2 & power / unlock blueprints / vehicle quick-spawn / radar ESP / performance |
| v2.3 | Boosts tab / easy preset / favourites / multi-coordinate bookmarks / one-click backup / status HUD / radar improvements |
| v2.4 | Settings tab / custom hotkeys / remember settings / free flight (first version) / vehicle speed / back to base / vacuum / refill soil / UI polish |
| v2.5 | Fixed vacuum (now uses `K2_SetActorLocation`), fixed free-flight camera roll |
| v2.6 | Omnidirectional free flight + landing protection / new base landing spot / vacuum filter / complete all missions / backpack view & empty / HUD altitude & speed / hook self-heal |
| v2.7 | **Bilingual Chinese / English UI**: top-right language dropdown (中文 / English, restarts to apply), ~330 UI strings + all item names and radar category names translated; wider window in English so nothing is clipped |

---

## AI-assisted notice

The code, UI and documentation of this project are the result of **AI-assisted creation**:

- Feature direction and requirements were decided by the project maintainer (the user) and verified by real in-game testing;
- Code, debugging, UI design and documentation were written by an AI (Doubao) under the maintainer's guidance;
- The code and docs may therefore contain mistakes or omissions — Issues / PRs are welcome.

---

## Known limitations

- **Single-player saves / host only**; does nothing for multiplayer clients.
- **Breaks when the game updates**: GNames / GWorld RVA offsets change; the constants in `astro_cheats.py` / `astro_extra.py` must be re-verified.
- Edits go to **memory**; the save file only changes when the game saves. Use "Back up current save to Desktop" beforehand if you want to roll back.
- Quit via "Restore everything / Quit" — do not kill the trainer from Task Manager: a forced kill leaves modified values in the game (the hook self-heals from the CDO on the next run, but changed attributes are not restored automatically).
- While seated in a shelter / vehicle seat your position follows the seat; stand up (press E) before teleporting.
- The status HUD has no FPS counter (no reliable frame-rate source is exposed); it shows position / altitude / speed / oxygen / power / health.
- "Empty backpack (destroy)" is irreversible — the app asks for confirmation first.
- Spawning items / completing missions / unlocking blueprints **change game progress** — use at your own discretion.

---

## Disclaimer

This project is for **single-player learning, research and entertainment** only: it reads and writes the local process memory, does not modify game files, does not use the network and contains no multiplayer cheating features.

Do not use it in multiplayer or in any way that affects other players' experience. The user takes sole responsibility for save corruption, progress anomalies or account issues caused by using this tool.

Astroneer is a trademark and copyright work of System Era Softworks; this project is not affiliated with the official game.

## Credits

- [TheDarkGuardian/Astroneer-Trainer](https://github.com/TheDarkGuardian/Astroneer-Trainer) (MIT): UE4 reflection approach and offset constants for 1.47.12.0.
- PyQt5 / PyInstaller: UI and single-file packaging.

## Contributing

Issues / PRs are welcome for new features, version updates or UI improvements. Please test on your own game version before submitting and mention your test environment (game version / Windows version / Python version) in the PR description.

## License

[MIT](LICENSE)