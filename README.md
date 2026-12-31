# DailyGameHub · 五游日常

[English](README.en.md) · [MIT 许可证](LICENSE)

一个 Windows 桌面面板，把五款游戏已有的日常助手按顺序运行。今天只想跑崩铁和绝区零？关闭其他三款的开关，拖动左侧六点手柄排序，再点「开始日常」。中途退出后，关掉已完成的项目即可继续。

> 第三方自动化可能违反游戏规则，并带来账号风险。面板需要管理员权限，会运行你所选择的程序。请只使用可信的源码、助手目录和安装包，首次运行请在旁观察并核对资源消耗选项。

## 快速开始

适用于 Windows 10/11 x64。开发和测试使用 Python 3.12 x64，需包含 Tk。补装助手需要系统的 `curl.exe` 和支持对应压缩格式的 `tar.exe`。

克隆仓库后，在 PowerShell 中执行下列命令。也可以从 GitHub 下载源码 ZIP，解压到固定目录后从第三行开始执行。

```powershell
git clone https://github.com/Lafree317/DailyGameHub.git
cd DailyGameHub
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe daily.py
```

1. 点「区服与路径」。在左侧下拉框选游戏，右侧选区服。用「浏览」选择对应的游戏 EXE、助手所在文件夹和需要的启动器。可以只配一款。保存后面板重启。
2. 点该行「设置」。缺少助手时会下载下表固定版本，按 [packages.json](packages.json) 核对大小和 SHA-256，解压后补齐缺失文件。可取消并续传。程序不下载游戏，不自动升级现有助手。
3. 在助手中核对账号、区服、游戏路径、任务和消耗。已有配置不会自动改写。先完成游戏更新、登录和首次声明，再完全退出助手，包括托盘进程。
4. 点「全部关闭」，打开已配置游戏的开关，点「开始日常」。游戏窗口保持无遮挡，执行期间暂停使用键鼠。按 Esc 或点「停止」取消队列，游戏可能留在桌面。

## 区服和适配范围

| 游戏 | 助手和固定版本 | 已在开发机使用的组合 | 配置要点 |
| --- | --- | --- | --- |
| 原神 | [BetterGI 0.69.0](https://github.com/babalae/better-genshin-impact/releases/tag/0.69.0) | 国服 | 国服选 YuanShen.exe，国际服选 GenshinImpact.exe。使用 TriDaily 流程，优先合成浓缩树脂，需要晶核、树脂空位和长效历练点。 |
| 崩坏：星穹铁道 | [三月七助手 v2026.12.26](https://github.com/moesnow/March7thAssistant/releases/tag/v2026.12.26) | 国服 | 两种 PC 客户端均按 StarRail.exe 路径区分，区服由客户端决定。游戏启动器可选。首次需本人确认声明。 |
| 绝区零 | [一条龙 v2.6.2](https://github.com/OneDragon-Anything/ZenlessZoneZero-OneDragon/releases/tag/v2.6.2) | 国际服亚洲 | 实例 01，支持国服、亚洲、美洲、欧洲及港澳台。按所选服务器当地 04:00 检查当日运行记录。 |
| 明日方舟 | [MAA v6.23.5](https://github.com/MaaAssistantArknights/MaaAssistantArknights/releases/tag/v6.23.5) | 国服 PC | 直接启动 MAA，任务和消耗由 MAA 管理。选择 PC 连接，配置客户端路径、启动后运行任务、启动 PC 客户端，以及完成后退出客户端和 MAA。面板「设置」跳过本次自动运行。 |
| 明日方舟：终末地 | [MaaEnd v3.7.1](https://github.com/MaaEnd/MaaEnd/releases/tag/v3.7.1) | 国服 PC | 额外选择启动器 EXE。新建 EndfieldDaily 实例按所选区服填写 CN 或 Global，默认干员经验五级。请先确认关卡解锁、队伍可通关。 |

上表记录开发机的配置，未对所有组合完成端到端验证。其他区服属于实验性选项，尤其要确认助手是否支持当地 PC 客户端和界面语言。选择区服不会切换账号、转移存档或改变游戏内服务器。切换客户端时建议使用独立的助手文件夹，或在助手中同步调整已有配置。建议游戏界面使用简体中文。

## 定时与运行

- 「全局设置」可切换简体中文和 English。面板语言独立于游戏和助手。
- 开机启动只在 Windows 登录后打开面板。每日定时按电脑本地时间执行，单独勾选游戏，沿用主面板排序。两项默认关闭，保存后通过 Windows 任务计划程序注册。移动项目后请重新保存。
- 定时触发需要已登录、唤醒且未锁屏。忙碌或错过时不补跑。可关闭面板等待触发。手动运行 `python daily.py --auto` 会检查全部游戏并倒计时 6 秒。每次打开面板默认全部开启。
- 每款助手最多运行 60 分钟。助手或游戏残留时暂停后续任务。部分助手只能判断进程结束，请在游戏内确认奖励。

## 数据、排错与贡献

程序把个人数据放在 `%LOCALAPPDATA%\TriDaily`。其中 `clients.json` 保存路径和区服，`settings.json` 保存偏好，`queue-order.json` 保存排序，`logs` 保存调度记录。助手会自行管理各自的数据、网络服务和日志。面板不要求输入密码。请勿提交本机配置、账号截图、令牌或原始日志。

下载失败时检查 GitHub 连接、磁盘空间和解压工具。已有文件不会被覆盖，损坏或混用版本时建议先备份配置，再指定新空目录。卸载前先关闭两项计划设置并保存。删除源码不会删除助手及用户数据。

在 Windows 桌面运行 `python -m unittest` 执行离线测试。提交问题时请注明系统、助手版本、区服、复现步骤及脱敏错误信息。

## 接入其他游戏

1. 在 `catalog.py` 中添加带稳定标识的 `GameSpec`，配置区服、启动命令、设置命令、必要文件及双语文案。现有排序和定时选择沿用中文名称，更名时需兼容旧数据。
2. 在 `packages.json` 固定官方发布包、字节数和 SHA-256。在 `profiles.py` 注册只读校验器，需要默认配置时再添加初始化函数。已有的助手配置由助手管理。
3. 如需读取本次运行记录、识别特殊退出码或优雅停止，在 `runner.py` 中注册 RunHooks。保留默认的队列取消、占用检查和超时处理。
4. 在 Windows 上运行 `python -m unittest`。为新助手补充启动参数、配置迁移、停止与结果判定测试。记录实测的客户端和助手版本。

本仓库只发布面板源码，采用 [MIT](LICENSE)。游戏、图标、助手及其资源归各自权利人所有，适用各自许可。本项目与游戏发行商及上述助手项目无官方隶属关系。
