# DailyGameHub

[简体中文](README.md) · [MIT License](LICENSE)

A Windows desktop panel that runs five game assistants in sequence. To run only Star Rail and Zenless Zone Zero, deselect all games, enable those two, drag their dotted handles into order and press **Start**. After an interruption, turn off completed games and run the remaining queue.

> Third-party automation can violate game rules and put accounts at risk. This panel requests administrator privileges and launches the programs you select. Use trusted sources and folders, review resource spending and supervise the first run.

## Quick start

For Windows 10/11 x64. Development uses 64-bit Python 3.12 with Tk. Automatic assistant installation requires Windows curl.exe and a tar.exe build that supports the package format.

Run in PowerShell. If you downloaded the source ZIP, extract it to a permanent directory, open PowerShell there and start at line three.

```powershell
git clone https://github.com/Lafree317/DailyGameHub.git
cd DailyGameHub
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe daily.py
```

1. Choose **全局设置 → English → 保存** to switch the panel language. Click **Clients**, select a game and region, then browse for its executable, assistant folder and launcher where required. Unused games can stay blank. Saving changes restarts the panel.
2. Click **Settings** beside the game. If needed, the panel downloads the pinned upstream package, verifies its size and SHA-256 against [packages.json](packages.json), then extracts missing files. Interrupted downloads can resume. The panel does not install games or automatically upgrade existing assistants.
3. Verify the account, region, game path, tasks and spending options in the assistant. Existing settings are preserved. Update the game, sign in and handle first-run prompts yourself. Exit the game and assistant, including tray processes.
4. Choose **Deselect all**, enable configured games and press **Start**. Keep game windows visible and avoid using the mouse or keyboard. Press Esc in the panel or click **Stop** to cancel. The game can remain open.

## Client support

| Game | Pinned assistant | Development setup | Configuration |
| --- | --- | --- | --- |
| Genshin Impact | [BetterGI 0.69.0](https://github.com/babalae/better-genshin-impact/releases/tag/0.69.0) | CN | Select YuanShen.exe for CN or GenshinImpact.exe for Global. The TriDaily flow prioritizes Condensed Resin. Check Crystal Cores, storage room and Long-Term Encounter Points. |
| Honkai: Star Rail | [March 7th Assistant v2026.12.26](https://github.com/moesnow/March7thAssistant/releases/tag/v2026.12.26) | CN | Select the matching StarRail.exe installation. The PC client determines the server. The launcher is optional. Review the first-run notice. |
| Zenless Zone Zero | [OneDragon v2.6.2](https://github.com/OneDragon-Anything/ZenlessZoneZero-OneDragon/releases/tag/v2.6.2) | Global · Asia | Instance 01. Choose CN, Asia, Americas, Europe or TW/HK/MO. Daily record checks use 04:00 in the selected server time zone. |
| Arknights | [MAA v6.23.5](https://github.com/MaaAssistantArknights/MaaAssistantArknights/releases/tag/v6.23.5) | CN PC | MAA owns its tasks and spending settings. Select PC, set the game path, enable starting the PC client and running tasks on launch, then exit both the game and MAA on completion. Settings skips auto-run for that launch. |
| Arknights: Endfield | [MaaEnd v3.7.1](https://github.com/MaaEnd/MaaEnd/releases/tag/v3.7.1) | CN PC | Also set the launcher EXE. New EndfieldDaily profiles use CN or Global for launch and default to Operator EXP level 5. Check access and team strength first. |

The table describes the development setup. End-to-end coverage varies. Other region combinations are experimental and depend on upstream PC client and UI language support. Region selection does not switch accounts, move saves or change the in-game server. Use separate assistant folders for different clients or update existing assistant profiles yourself. Simplified Chinese game interfaces are recommended.

## Scheduling

- Preferences controls the panel language independently of games and assistants.
- Open at sign-in opens the panel without starting games. Daily schedule uses local computer time, its own game selection and the saved panel order. Both default to off. Saving registers Windows Task Scheduler entries. Save again after moving the project.
- The panel can be closed at trigger time. Stay signed in, awake and unlocked. Missed or busy runs are skipped. Manual `python daily.py --auto` checks all games and starts a six-second countdown. All toggles default to on when reopening.
- Each assistant has a 60-minute limit. Leftover game or assistant processes pause the queue. Some integrations only detect process completion. Verify rewards in the game.

## Data and troubleshooting

Local files live under `%LOCALAPPDATA%\TriDaily`. Paths and regions are in `clients.json`, preferences in `settings.json`, order in `queue-order.json` and queue logs in `logs`. Assistants manage their own files, services and logs. The panel does not ask for passwords. Do not upload personal settings, account screenshots, tokens or raw logs.

For download failures, check GitHub connectivity, free space and archive support. Existing files are preserved. For corrupt or mixed versions, back up settings and select an empty folder. Before uninstalling, disable both scheduled options and save. Removing the source leaves assistants and user data intact.

Run `python -m unittest` from a Windows desktop for offline tests. When reporting issues, include OS, assistant version, region, reproduction steps and redacted errors.

## Adding another game

1. Register a stable key and a GameSpec in catalog.py. Specify regions, separate run and settings commands, required files and both display languages. Preserve existing Chinese names used in saved order and schedules or migrate them explicitly.
2. Pin the upstream archive, size and SHA-256 in packages.json. Register a read-only validator in profiles.py. Add an initializer only for missing defaults. Preserve existing assistant profiles.
3. Register RunHooks in runner.py for run-specific evidence, special exit codes or a graceful stop command. Keep cancellation, process checks and timeouts in the common queue.
4. Run `python -m unittest` on Windows. Add tests for command arguments, upgrades, cancellation and completion. Record the client and assistant versions actually tested.

The panel source is released under the [MIT License](LICENSE). Games, icons, assistants and assets remain subject to their respective licenses. This independent project is unaffiliated with the game publishers or assistant developers.
