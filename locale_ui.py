"""面板显示文字。任务标识和助手配置始终使用原值。"""
import tkinter as tk
from profiles import JOBS
from clients import REGIONS

language = "zh"
EN = dict(line.split("|",1) for line in """五游日常|Daily Games
区服与路径|Clients
请先在「区服与路径」中选择游戏和启动器|Select the game and launcher in Clients first.
全局设置|Preferences
运行日志|Logs
开关选择本次游戏，拖动左侧六点排序。顺序自动保存。|Select games for this run. Drag the dots to reorder. Order is saved automatically.
全部关闭|Deselect all
全部开启|Select all
开始日常|Start
停止|Stop
准备就绪|Ready
设置|Settings
待运行|Ready
待安装|Not installed
安装中|Installing
设置已保存|Preferences saved
界面语言|Display language
开机启动|Open at sign-in
登录 Windows 后打开面板，不运行游戏。|Open the panel when you sign in to Windows. Games will not start.
每日定时|Daily schedule
本地时间|Local time
定时游戏|Scheduled games
按主面板顺序执行，独立于本次开关。|Uses the panel order and a separate selection.
请保持电脑唤醒、已登录且未锁屏。错过或忙碌时跳过。|Stay signed in, awake and unlocked. Missed or busy runs are skipped.
仅切换面板语言，助手和游戏语言保持不变。|Only the panel language changes. Games and assistants keep their own language.
保存|Save
取消|Cancel
无法保存设置|Could not save preferences
设置无效|Invalid preferences
请输入 24 小时制时间，例如 08:30|Enter a 24-hour time such as 08:30.
请至少选择一款定时游戏|Select at least one game for the schedule.
任务名称冲突，已保留原任务|A task with this name already exists. It was left unchanged.
点击「设置」可自动安装缺少的助手|Click Settings to install a missing assistant.
顺序未保存，仅本次生效|Order changed for this session only.
方舟任务和资源消耗以 MAA 设置为准。原神需要足够的长效历练点和浓缩树脂空位。|MAA controls resource use. Genshin needs Long-Term Encounter Points and room for Condensed Resin.
第三方自动化存在账号风险。工具不保存密码，登录或验证请本人操作。|Automation carries account risks. Sign in and verify manually. Passwords are not saved.
从官方 GitHub 下载，校验通过后安装。取消后可再次点击设置续传。|Downloading from GitHub. Installation starts after verification. Click Settings to resume.
取消安装|Cancel install
已取消安装|Installation canceled
安装异常|Installation error
已取消，未启动助手|Canceled. Assistant not launched.
安装失败，可点击设置重试|Installation failed. Click Settings to retry.
提示|Notice
请先退出已打开的游戏和助手，包括托盘里的助手。|Exit all games and assistants, including those in the system tray.
设置好后请完全退出助手，再点击开始|Exit the assistant before starting.
无法打开助手|Could not launch assistant
流程结束|Finished
正在启动|Starting
执行中|Running
跳过|Skipped
排队中|Queued
请至少选一款游戏|Select at least one game.
请先退出已打开的游戏和助手|Exit open games and assistants first.
如果助手仍在托盘运行，请右键退出。|Right-click tray icons to exit background assistants.
请点击对应游戏的「设置」安装助手|Click Settings next to the game to install its assistant.
待首次确认|Consent needed
首次使用需要本人确认三月七助手声明|Review the March 7th Assistant notice first.
请点崩铁右侧的「设置」，在三月七助手中阅读并确认声明。|Open Star Rail Settings to read and accept the assistant notice.
完全退出助手后，回到这里点击「开始日常」。之后双击桌面快捷方式即可自动执行。|Exit the assistant, then click Start. Use the desktop shortcut for future runs.
启动检查未通过|Preflight failed
请检查配置|Check your settings
已取消自动启动|Auto-start canceled
正在启动，请保持游戏窗口无遮挡。|Starting. Keep the game window visible.
需要中断时请切回本窗口点击「停止」。|Return to this window and click Stop to interrupt.
下载中断后可再次点击「设置」续传。已有配置会保留。|Click Settings to resume interrupted downloads. Existing settings are preserved.
运行期间请勿操作键鼠，切回本窗口可以停止队列。|Avoid using the mouse or keyboard. Return here to stop the queue.
未运行|Not run
「流程结束」只表示助手结束了本轮流程。实际领奖以游戏内为准。|Finished means the assistant exited. Check rewards in the game.
中断后关闭已完成游戏的开关，再点「开始日常」。|To resume, turn off completed games and click Start.
正在取消安装，请稍候|Canceling installation…
停止日常|Stop queue
停止当前助手并取消后续任务？游戏可能仍会保持打开。|Stop the assistant and cancel remaining tasks? The game may stay open.
未获得管理员权限，未启动游戏。|Administrator privileges required. No games started.
已有日常窗口，请从任务栏切回。|The panel is already open. Select it on the taskbar.
五游日常启动错误|Daily Games startup error
未见结束记录|No end record
需核对领奖|Check rewards
有项目待核对|Needs review
未见新记录|No new record
已取消|Canceled
已停止|Stopped
超时停止|Timed out
未检测到游戏|Game not seen
启动或检查异常|Launch error
请退出游戏或助手，再勾选剩余项目运行|Exit the game or assistant and select remaining games.
已停止队列，未强制结束游戏。请检查屏幕上的游戏。|Queue stopped. Check any games still open.
队列结束，部分任务请查看日志核对|Queue finished. Check logs for details.
队列结束，请在游戏内核对奖励|Queue finished. Check in-game rewards.
操作超时，请重试|Timed out. Please retry.
下载缓存空间不足，请清理 C 盘|Insufficient download space on drive C.
校验官方发布包 SHA-256|Checking SHA-256
安装包校验失败，已丢弃。请重新点击设置下载|Checksum failed. Click Settings to download again.
目标盘空间不足，无法解压|Insufficient disk space to extract files.
正在解压已验证的安装包|Extracting verified package
解压失败，请检查磁盘空间或 Windows 的 tar.exe|Extraction failed. Check free space and Windows tar.exe.
安装包目录结构异常，未安装|Unexpected package layout. Nothing installed.
正在补齐文件，保留已有配置|Adding missing files and preserving preferences
缺少助手文件，请检查安装目录和安全软件记录|Missing files. Check the installation folder and security logs.
请检查 BetterGI 的启动路径与联动启动|Check the game path and linked launch in BetterGI.
请检查 BetterGI 的 TriDaily 任务和结束操作，已阻止运行|Check the TriDaily tasks and completion action in BetterGI.
请检查三月七本地游戏路径|Check the Star Rail game path.
请关闭三月七的体力补充、道具兑换及遗器清理|Disable Power refills, item exchange and relic cleanup.
请检查一条龙实例 01 的游戏路径和区服设置|Check the game path and server for OneDragon instance 01.
一条龙任务范围已更改，请检查勾选项|Check the selected OneDragon tasks.
请关闭一条龙的储蓄电量和以太电池补充|Disable Backup Battery Charge and Ether Batteries.
请恢复 MaaEnd 中的 EndfieldDaily 实例名称|Restore the EndfieldDaily instance name in MaaEnd.
请在 MaaEnd 选择 PC 前台连接|Select PC foreground control in MaaEnd.
请检查终末地的启动、日常任务和退出顺序|Check Endfield launch, daily tasks and exit order.
请在协议空间选择按次数、单倍领取、理智不足结束任务|Use count mode, single rewards and stop when out of Sanity.
终末地奖励配置含额外消耗，请关闭自动升级和制作|Disable automatic upgrades and crafting in Endfield.
本次定时已跳过|Scheduled run skipped
日常执行中|Running
正在停止|Stopping""".splitlines())

for job,name,region,description in zip(JOBS,
    ("Genshin Impact","Honkai: Star Rail","Zenless Zone Zero","Arknights","Arknights: Endfield"),
    ("CN","CN","Global · Asia","CN · PC","CN · PC"),
    ("BetterGI   ·   Resin, commissions, expeditions and BP",
     "March 7th   ·   Bud of Memories, training and assignments",
     "OneDragon   ·   Check-in, shop, coffee and combat",
     "MAA   ·   Current profile and automatic exit",
     "MaaEnd   ·   Operator EXP V, Dijiang, friends and rewards")):
    EN.update({job.name:name,job.description:description})

EN.update(dict(REGIONS.values()))
PARTS = {"游戏路径未设置或无效，请打开「区服与路径」 ":"Set a valid game path in Clients for ",
         "请核对启动器路径及区服":"Check launcher path and region",
         "请核对客户端区服":"Check client region",
         "请核对 PC 路径、自动启动及完成后退出游戏和助手":"Check PC path, auto-start and exit actions",
         "区服与路径":"Clients","每日 ":"Daily ", "明日方舟：终末地":"Arknights: Endfield", **{j.name:EN[j.name] for j in JOBS},
         "正在安装 ":"Installing ", " 助手":" assistant", "无法安装 ":"Cannot install ",
         "下载中  ":"Downloading  ", "缺少助手或必要文件：":"Missing files for ",
         "已选择 ":"Selected ", " 款游戏":" games", " 秒后自动运行全部日常":"s until auto-start",
         " 秒后开始定时任务":"s until scheduled run", "日常执行中":"Running", "正在停止":"Stopping",
         "执行异常，":"Error: ", "队列暂停，仍有进程在运行  ":"Paused. Still running: ",
         "启动 ":"Launching ", " 助手退出码 ":" exit code ", "退出码 ":"Exit ",
         "，检测到游戏进程 ":", game detected ", "找不到 ":"Not found: ", "、":", ",
         "下载未完成（curl ":"Download failed (curl ", "），请检查网络和磁盘后再点设置续传":"). Check network and storage, then retry.",
         "安装路径包含链接，已停止：":"Link in install path: ", "安装目录文件冲突：":"File conflict: ",
         "终末地缺少 ":"Endfield missing ", "绝区零缺少资源 ":"ZZZ missing resources: "}


def tr(text):
    if language != "en" or not isinstance(text,str):
        return text
    if text in EN:
        return EN[text]
    if "\n" in text:
        return "\n".join(map(tr,text.split("\n")))
    for src,dst in PARTS.items():
        text = text.replace(src,dst)
    return text


class Localized:
    def __init__(self, parent, *, text, **kwargs):
        self.original = text
        super().__init__(parent,text=tr(text),**kwargs)

    def configure(self, cnf=None, **kwargs):
        if "text" in kwargs:
            self.original = kwargs["text"]
            kwargs["text"] = tr(self.original)
        return super().configure(cnf,**kwargs)

    config = configure


class Label(Localized,tk.Label):
    pass


class Button(Localized,tk.Button):
    pass


def refresh(widget):
    for child in widget.winfo_children():
        if isinstance(child,Localized):
            child.config(text=child.original)
        refresh(child)
