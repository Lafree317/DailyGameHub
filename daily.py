"""五游日常 Windows 桌面控制台。"""
import installer
import client_dialog
import clients
import preferences as prefs
import locale_ui as ui
from locale_ui import tr
import win32event
import ctypes
import os
from pathlib import Path
from queue import Queue, Empty
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk, ImageDraw
from profiles import JOBS, HSR, LOG, ROOT, read, validate, initialize
from storage import save_json
from runner import march_ready, occupied, run_queue

BG, INK, SUB = "#EFF3F8", "#16253C", "#536785"
BLUE, WHITE, GREEN, AMBER = "#244FC6", "#FFFFFF", "#08745D", "#9A5104"
FONT = "Microsoft YaHei UI"


def label(parent, text, size=10, color=INK, bold=False, **options):
    return ui.Label(parent, text=text, bg=parent["bg"], fg=color,
                    font=(FONT, size, "bold" if bold else "normal"), **options)


def button(parent, text, action, primary=False):
    return ui.Button(parent, text=text, command=action, cursor="hand2", bd=0,
                     padx=16, pady=8, relief="flat", font=(FONT, 10, "bold"),
                     fg=WHITE if primary else BLUE, bg=BLUE if primary else "#E5ECFF",
                     activebackground="#193DAB" if primary else "#D5E1FF",
                     activeforeground=WHITE if primary else BLUE)


ORDER = ROOT / "queue-order.json"


def load_order():
    by_name = {j.name: j for j in JOBS}
    try:
        names = read(ORDER)
        if isinstance(names, list) and len(names) == len(set(names)) and set(names) <= by_name.keys():
            return [by_name[name] for name in names] + [j for j in JOBS if j.name not in names]
    except (OSError, ValueError, TypeError):
        pass
    return list(JOBS)


def switch_image(on, scale):
    w, h = round(40 * scale), round(22 * scale)
    img = Image.new("RGBA", (w * 4, h * 4))
    pen = ImageDraw.Draw(img)
    pen.rounded_rectangle((0, 0, 4*w-1, 4*h-1), radius=2*h, fill=BLUE if on else "#B7C3D6")
    x = 4*(w-h) if on else 0
    m = round(10 * scale)
    pen.ellipse((x+m, m, x+4*h-m-1, 4*h-m-1), fill=WHITE)
    return ImageTk.PhotoImage(img.resize((w, h), Image.Resampling.LANCZOS))


class Panel:
    def __init__(self, win, auto=False):
        self.win = win
        self.restart = False
        self.prefs = prefs.load()
        ui.language = self.prefs["language"]
        self.signal = None
        self.planned = None
        self.dialog = None
        self.order = load_order()
        self.rows, self.toggles = {}, {}
        self.dragging = None
        self.scale = win.winfo_fpixels("1i") / 96
        self.switches = [switch_image(v, self.scale) for v in (False, True)]
        self.installing = None
        self.busy = False
        self.timer = None
        self.cancel = threading.Event()
        self.events = Queue()
        self.selected, self.states, self.icons, self.controls = {}, {}, [], []
        win.title(tr("五游日常"))
        win.configure(bg=BG)
        win.resizable(False, False)
        win.protocol("WM_DELETE_WINDOW", self.close)
        win.bind("<Escape>", lambda e: self.stop())
        if (ROOT / "daily.ico").is_file():
            win.iconbitmap(str(ROOT / "daily.ico"))
        head = tk.Frame(win, bg=BG)
        head.pack(fill="x", padx=26, pady=(20, 14))
        label(head, "五游日常", 21, bold=True).pack(side="left")
        self.options = button(head, "全局设置", self.settings)
        self.options.pack(side="right", padx=(10,0))
        self.controls.append(self.options)
        self.clients = button(head,"区服与路径",lambda:client_dialog.show(self,label,button))
        self.clients.pack(side="right",padx=(0,10))
        self.controls.append(self.clients)
        button(head, "运行日志", self.logs).pack(side="right")
        self.badge = label(head, "", 9, GREEN, True)
        self.badge.pack(side="left",padx=12)
        self.show_schedule()
        bar = tk.Frame(win, bg=BG)
        bar.pack(fill="x", padx=26, pady=(0, 8))
        label(bar, "开关选择本次游戏，拖动左侧六点排序。顺序自动保存。", 10, SUB).pack(side="left")
        self.all_btn = button(bar, "全部关闭", self.toggle_all)
        self.all_btn.config(bg=BG, padx=6, pady=3)
        self.all_btn.pack(side="right")
        self.controls.append(self.all_btn)
        self.listing = tk.Frame(win, bg=BG)
        self.listing.pack(fill="x", padx=26)
        self.listing.columnconfigure(0, weight=1)
        for job in self.order:
            self.card(job)
        lower = tk.Frame(win, bg=BG)
        lower.pack(fill="x", padx=26, pady=(12, 6))
        self.go = button(lower, "开始日常", self.start, True)
        self.go.configure(width=12)
        self.go.pack(side="right")
        self.abort = button(lower, "停止", self.stop)
        self.status = label(lower, "准备就绪", 11, bold=True, anchor="w")
        self.status.pack(side="left", fill="x", expand=True)
        self.info = label(win, "", 9, SUB, anchor="w", justify="left", height=2)
        self.info.pack(fill="x", padx=26, pady=(0, 14))
        self.idle_text()
        if any(installer.missing(j) for j in JOBS):
            self.status.config(text="点击「设置」可自动安装缺少的助手")
        self.resize()
        self.win.after(120, self.poll)
        if auto:
            self.timer = self.win.after(250, self.arm)

    def resize(self):
        win = self.win
        win.update_idletasks()
        width, height = max(755, win.winfo_reqwidth() + 65), win.winfo_reqheight()
        win.geometry(f"{width}x{height}+{(win.winfo_screenwidth()-width)//2}+{max(0,(win.winfo_screenheight()-height)//2)}")
    def show_schedule(self):
        self.badge.config(text="每日 " + self.prefs["time"] if self.prefs["daily"] else "")

    def settings(self):
        if self.busy or self.dialog:
            return
        self.disarm()
        box = self.dialog = tk.Toplevel(self.win,bg=BG)
        box.title(tr("全局设置"))
        box.transient(self.win)
        box.resizable(False,False)
        cfg = self.prefs
        language = tk.StringVar(box,cfg["language"])
        startup = tk.BooleanVar(box,cfg["startup"])
        daily = tk.BooleanVar(box,cfg["daily"])
        clock = tk.StringVar(box,cfg["time"])
        games = {j:tk.BooleanVar(box,j.name in cfg["games"]) for j in self.order}

        def section():
            frame = tk.Frame(box,bg=WHITE,padx=18,pady=12)
            frame.pack(fill="x",padx=20,pady=5)
            return frame

        def toggle(parent, title, var):
            row = tk.Frame(parent,bg=WHITE)
            row.pack(fill="x")
            label(row,title,11,bold=True).pack(side="left")
            tk.Checkbutton(row,variable=var,image=self.switches[0],selectimage=self.switches[1],
                           bg=WHITE,activebackground=WHITE,selectcolor=WHITE,indicatoron=False,
                           bd=0,highlightthickness=0,cursor="hand2").pack(side="right")

        label(box,"全局设置",16,bold=True).pack(anchor="w",padx=20,pady=(15,6))
        top = section()
        row = tk.Frame(top,bg=WHITE)
        row.pack(fill="x")
        label(row,"界面语言",11,bold=True).pack(side="left")
        for value, caption in (("en","English"),("zh","简体中文")):
            tk.Radiobutton(row,text=caption,value=value,variable=language,bg=WHITE,
                           activebackground=WHITE,fg=INK,font=(FONT,10),cursor="hand2").pack(side="right",padx=5)
        label(top,"仅切换面板语言，助手和游戏语言保持不变。",9,SUB).pack(anchor="w",pady=(5,0))
        login = section()
        toggle(login,"开机启动",startup)
        label(login,"登录 Windows 后打开面板，不运行游戏。",9,SUB).pack(anchor="w",pady=(5,0))
        sched = section()
        toggle(sched,"每日定时",daily)
        row = tk.Frame(sched,bg=WHITE)
        row.pack(fill="x",pady=9)
        label(row,"本地时间",10).pack(side="left")
        entry = tk.Entry(row,width=7,textvariable=clock,font=("Consolas",13),justify="center",
                         highlightthickness=1,highlightbackground="#BCC9DE",bd=0,fg=INK)
        entry.pack(side="left",padx=12,ipady=4)
        label(row,"HH:MM",9,SUB).pack(side="left")
        label(sched,"定时游戏",10,bold=True).pack(anchor="w")
        grid = tk.Frame(sched,bg=WHITE)
        grid.pack(fill="x",pady=4)
        for n,(job,var) in enumerate(games.items()):
            tk.Checkbutton(grid,text=tr(job.name),variable=var,bg=WHITE,activebackground=WHITE,
                           fg=INK,font=(FONT,10),cursor="hand2").grid(row=n//2,column=n%2,sticky="w",padx=(0,22))
        label(sched,"按主面板顺序执行，独立于本次开关。",9,SUB).pack(anchor="w")
        label(sched,"请保持电脑唤醒、已登录且未锁屏。错过或忙碌时跳过。",9,AMBER).pack(anchor="w",pady=(3,0))

        def close():
            self.dialog = None
            box.destroy()

        def save():
            data = dict(language=language.get(),startup=startup.get(),daily=daily.get(),
                        time=clock.get().strip(),games=[j.name for j,v in games.items() if v.get()])
            try:
                prefs.save(data)
            except Exception as exc:
                messagebox.showerror(tr("无法保存设置"),tr(str(exc)),parent=box)
                return
            close()
            self.prefs = data
            ui.language = data["language"]
            self.win.title(tr("五游日常"))
            ui.refresh(self.win)
            self.show_schedule()
            self.status.config(text="设置已保存")
            self.idle_text()
            self.resize()

        foot = tk.Frame(box,bg=BG)
        foot.pack(fill="x",padx=20,pady=(8,16))
        button(foot,"保存",save,True).pack(side="right")
        button(foot,"取消",close).pack(side="right",padx=10)
        box.protocol("WM_DELETE_WINDOW",close)
        box.bind("<Escape>",lambda e:close())
        box.bind("<Return>",lambda e:save())
        box.update_idletasks()
        x = self.win.winfo_rootx()+(self.win.winfo_width()-box.winfo_reqwidth())//2
        y = self.win.winfo_rooty()+(self.win.winfo_height()-box.winfo_reqheight())//2
        box.geometry(f"+{max(0,x)}+{max(0,y)}")
        box.grab_set()

    def scheduled(self):
        if not self.prefs["daily"] or self.busy or self.timer or self.dialog or self.dragging or self.win.grab_current():
            return
        if not prefs.unlocked():
            self.status.config(text="本次定时已跳过")
            return
        self.planned = [j for j in self.order if j.name in self.prefs["games"]]
        self.win.deiconify()
        if self.preflight(self.planned):
            for j in self.order:
                self.set_state(j,"排队中" if j in self.planned else "跳过")
            self.countdown(6)
        else:
            self.planned = None

    def card(self, job):
        row = tk.Frame(self.listing, bg=WHITE, padx=12, pady=12,
                       highlightthickness=2, highlightbackground=WHITE)
        self.rows[job] = row
        row.grid(row=self.order.index(job), column=0, sticky="ew", pady=4)
        grip = tk.Canvas(row, width=26, height=38, bg=WHITE, highlightthickness=0,
                         cursor="size_ns", takefocus=True, highlightcolor=BLUE)
        grip.pack(side="left", padx=(0, 8))
        for x in (9, 17):
            for y in (11, 19, 27):
                grip.create_oval(x-2, y-2, x+2, y+2, fill="#899AB4", outline="")
        grip.bind("<ButtonPress-1>", lambda e: self.begin_drag(job))
        grip.bind("<B1-Motion>", lambda e: self.drag(e.y_root))
        grip.bind("<ButtonRelease-1>", lambda e: self.end_drag())
        for key, step in (("<Up>", -1), ("<Down>", 1)):
            grip.bind(key, lambda e, d=step: self.move(job, self.order.index(job)+d))
        enabled = tk.BooleanVar(value=True)
        self.selected[job] = enabled
        toggle = tk.Checkbutton(row, variable=enabled, bg=WHITE, activebackground=WHITE,
                                image=self.switches[0], selectimage=self.switches[1],
                                selectcolor=WHITE, indicatoron=False, bd=0, relief="flat",
                                offrelief="flat", overrelief="flat", highlightthickness=0,
                                cursor="hand2", command=self.changed)
        toggle.pack(side="left", padx=(0, 18))
        self.controls.append(toggle)
        self.toggles[job] = toggle
        icon = Path(os.environ["APPDATA"]) / job.icon
        try:
            with Image.open(icon) as image:
                photo = ImageTk.PhotoImage(image.resize((48, 48), Image.Resampling.LANCZOS))
        except (OSError, ValueError, tk.TclError):
            # Launcher updates can replace or remove icons while the panel is loading.
            photo = None
        if photo is not None:
            self.icons.append(photo)
            tk.Label(row, image=photo, bg=WHITE).pack(side="left", padx=(0, 14))
        body = tk.Frame(row, bg=WHITE)
        body.pack(side="left")
        title = tk.Frame(body, bg=WHITE)
        title.pack(anchor="w")
        label(title, job.name, 13, bold=True).pack(side="left")
        label(title, job.region, 9, GREEN, True).pack(side="left", padx=9)
        label(body, job.description, 9, SUB).pack(anchor="w", pady=(4, 0))
        settings = button(row, "设置", lambda: self.open_helper(job))
        settings.pack(side="right")
        self.controls.append(settings)
        state = label(row, "待运行", 10, SUB, True, width=13)
        state.pack(side="right", padx=(8, 4))
        self.states[job] = state
        if installer.missing(job):
            self.set_state(job, "待安装")

    def toggle_all(self):
        value = len(self.jobs()) != len(self.order)
        for flag in self.selected.values():
            flag.set(value)
        self.changed()

    def begin_drag(self, job):
        if not self.busy:
            self.disarm()
            self.dragging = job
            self.rows[job].config(highlightbackground=BLUE)

    def drag(self, y):
        if self.dragging:
            target = min(self.order, key=lambda j: abs(
                self.rows[j].winfo_rooty() + self.rows[j].winfo_height()/2 - y))
            self.move(self.dragging, self.order.index(target))

    def end_drag(self):
        if self.dragging:
            self.rows[self.dragging].config(highlightbackground=WHITE)
            self.dragging = None

    def move(self, job, index):
        if self.busy or not 0 <= index < len(self.order) or self.order[index] == job:
            return
        self.order.remove(job)
        self.order.insert(index, job)
        for i, item in enumerate(self.order):
            self.rows[item].grid_configure(row=i)
        self.changed()
        try:
            save_json(ORDER, [j.name for j in self.order])
        except OSError:
            self.status.config(text="顺序未保存，仅本次生效")

    def idle_text(self):
        self.info.config(text="方舟任务和资源消耗以 MAA 设置为准。原神需要足够的长效历练点和浓缩树脂空位。\n第三方自动化存在账号风险。工具不保存密码，登录或验证请本人操作。")

    def jobs(self):
        return [job for job in self.order if self.selected[job].get()]

    def changed(self):
        self.disarm()
        for j in JOBS:
            self.set_state(j, ("待安装" if installer.missing(j) else "待运行") if j in self.jobs() else "跳过")
        self.all_btn.config(text="全部关闭" if len(self.jobs()) == len(JOBS) else "全部开启")
        self.status.config(text=f"已选择 {len(self.jobs())} 款游戏")
        self.idle_text()

    def logs(self):
        LOG.mkdir(exist_ok=True, parents=True)
        os.startfile(LOG)

    def install_helper(self, job):
        self.installing = job
        self.busy = True
        self.cancel.clear()
        for c in [self.go, *self.controls]:
            c.config(state="disabled")
        self.set_state(job, "安装中")
        self.status.config(text=f"正在安装 {job.name} 助手")
        self.info.config(text="从官方 GitHub 下载，校验通过后安装。取消后可再次点击设置续传。")
        self.abort.config(text="取消安装", state="normal")
        self.abort.pack(side="right", padx=10)

        def worker():
            def report(text):
                self.events.put(("progress", job, text))
            try:
                installer.install(job, self.cancel, report)
                self.events.put(("installed", job, ""))
            except installer.Cancelled:
                self.events.put(("installed", job, "已取消安装"))
            except Exception as exc:
                self.events.put(("installed", job, str(exc) or "安装异常"))
        threading.Thread(target=worker, daemon=False).start()

    def finish_install(self, job, error):
        self.busy = False
        self.installing = None
        self.abort.pack_forget()
        for c in [self.go, *self.controls]:
            c.config(state="normal")
        self.changed()
        if self.cancel.is_set():
            self.status.config(text="已取消，未启动助手")
        elif error:
            self.status.config(text="安装失败，可点击设置重试")
            messagebox.showerror(tr("无法安装 " + job.name), tr(error))
        else:
            self.open_helper(job)

    def open_helper(self, job):
        if self.busy:
            return
        self.disarm()
        if occupied():
            messagebox.showinfo(tr("提示"), tr("请先退出已打开的游戏和助手，包括托盘里的助手。"))
            return
        if installer.missing(job):
            if not clients.paths_selected(job.key):
                self.status.config(text="请先在「区服与路径」中选择游戏和启动器")
                self.clients.invoke()
                return
            self.install_helper(job)
            return
        try:
            if job.game.is_file() and clients.paths_selected(job.key):
                initialize(job)
            subprocess.Popen(job.command(settings=True), cwd=job.gui.parent, creationflags=subprocess.CREATE_NO_WINDOW)
            self.status.config(text="设置好后请完全退出助手，再点击开始")
        except (OSError,ValueError) as e:
            messagebox.showerror(tr("无法打开助手"), str(e))

    def set_state(self, job, text):
        color = (GREEN if text == "流程结束" else BLUE if text in ("正在启动", "执行中")
                 else SUB if text in ("待运行", "跳过", "排队中") else AMBER)
        self.states[job].config(text=text, fg=color)

    def preflight(self, jobs=None):
        if jobs is None:
            jobs = self.jobs()
        if not jobs:
            self.status.config(text="请至少选一款游戏")
            return False
        try:
            if active := occupied():
                self.status.config(text="请先退出已打开的游戏和助手")
                self.info.config(text="、".join(active) + "\n如果助手仍在托盘运行，请右键退出。")
                return False
            absent = [j for j in jobs if installer.missing(j)]
            if absent:
                for j in absent:
                    self.set_state(j, "待安装")
                self.status.config(text="请点击对应游戏的「设置」安装助手")
                self.info.config(text="缺少助手或必要文件：" + "、".join(j.name for j in absent))
                return False
            for job in jobs:
                validate(job)
            if HSR in jobs and not march_ready():
                self.set_state(HSR, "待首次确认")
                self.status.config(text="首次使用需要本人确认三月七助手声明")
                self.info.config(text="请点崩铁右侧的「设置」，在三月七助手中阅读并确认声明。\n完全退出助手后，回到这里点击「开始日常」。之后双击桌面快捷方式即可自动执行。")
                return False
        except Exception as error:
            self.status.config(text="启动检查未通过")
            messagebox.showerror(tr("请检查配置"), tr(str(error)))
            return False
        return True

    def arm(self):
        self.timer = None
        if not self.busy and self.preflight():
            self.countdown(6)

    def countdown(self, left):
        if left <= 0:
            self.timer = None
            if self.planned and not prefs.unlocked():
                self.planned = None
                self.changed()
                self.status.config(text="本次定时已跳过")
                self.abort.pack_forget()
                return
            self.start()
            return
        self.status.config(text=f"{left} 秒后开始定时任务" if self.planned else f"{left} 秒后自动运行全部日常")
        self.abort.config(text="取消")
        self.abort.pack(side="right", padx=10)
        self.timer = self.win.after(1000, self.countdown, left - 1)

    def disarm(self):
        if self.timer is not None:
            self.win.after_cancel(self.timer)
            self.timer = None
            self.abort.pack_forget()
            if self.planned:
                self.planned = None
                self.changed()
            self.status.config(text="已取消自动启动")

    def start(self):
        if self.busy:
            return
        jobs = self.planned or self.jobs()
        self.planned = None
        self.disarm()
        self.abort.pack_forget()
        if not self.preflight(jobs):
            for j in JOBS:
                if self.states[j].original == "排队中":
                    self.set_state(j, "未运行")
            return
        self.busy = True
        self.cancel.clear()
        self.started = time.monotonic()
        for c in [self.go, *self.controls]:
            c.config(state="disabled")
        for j in JOBS:
            self.set_state(j, "排队中" if j in jobs else "跳过")
        self.abort.config(text="停止", state="normal")
        self.abort.pack(side="right", padx=10)
        self.info.config(text="正在启动，请保持游戏窗口无遮挡。\n需要中断时请切回本窗口点击「停止」。")
        self.win.iconify()

        def worker():
            try:
                msg = run_queue(jobs, self.cancel,
                                lambda j, s: self.events.put(("row", j, s)),
                                lambda s: self.events.put(("note", None, s)))
            except Exception as e:
                msg = "执行异常，" + str(e)[:28]
            self.events.put(("end", None, msg))
        threading.Thread(target=worker, daemon=False).start()

    def poll(self):
        if self.signal is not None and win32event.WaitForSingleObject(self.signal,0) == 0:
            self.scheduled()
        try:
            while True:
                kind, job, text = self.events.get_nowait()
                if kind == "progress":
                    self.info.config(text=text + "\n下载中断后可再次点击「设置」续传。已有配置会保留。")
                elif kind == "installed":
                    self.finish_install(job, text)
                elif kind == "row":
                    self.set_state(job, text)
                elif kind == "note":
                    self.info.config(text=text[:72] + "\n运行期间请勿操作键鼠，切回本窗口可以停止队列。")
                else:
                    self.busy = False
                    for c in [self.go, *self.controls]:
                        c.config(state="normal")
                    for job in JOBS:
                        if self.states[job].original == "排队中":
                            self.set_state(job, "未运行")
                    self.abort.pack_forget()
                    self.status.config(text=text)
                    self.info.config(text="「流程结束」只表示助手结束了本轮流程。实际领奖以游戏内为准。\n中断后关闭已完成游戏的开关，再点「开始日常」。")
                    self.win.deiconify()
        except Empty:
            pass
        if self.busy and not self.installing:
            elapsed = int(time.monotonic() - self.started)
            self.status.config(text=("正在停止" if self.cancel.is_set() else "日常执行中") +
                               f"    {elapsed // 60:02d}:{elapsed % 60:02d}")
        self.win.after(250, self.poll)

    def stop(self):
        self.disarm()
        if self.busy:
            self.cancel.set()
            self.abort.config(state="disabled")

    def close(self):
        if not self.busy:
            self.win.destroy()
        elif self.installing:
            self.stop()
            self.status.config(text="正在取消安装，请稍候")
        elif messagebox.askyesno(tr("停止日常"), tr("停止当前助手并取消后续任务？游戏可能仍会保持打开。")):
            self.stop()


def main():
    ui.language = prefs.load()["language"]
    ctypes.windll.user32.SetProcessDPIAware()
    if not ctypes.windll.shell32.IsUserAnAdmin():
        args = subprocess.list2cmdline([str(Path(__file__).resolve()), *sys.argv[1:]])
        result = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, args, None, 1)
        if result <= 32:
            ctypes.windll.user32.MessageBoxW(None, tr("未获得管理员权限，未启动游戏。"), tr("五游日常"), 48)
        return
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    signal = win32event.CreateEvent(None,False,False,prefs.SIGNAL)
    mutex = kernel.CreateMutexW(None, False, "Local\\TriDailyPanel")
    if not mutex or ctypes.get_last_error() == 183:
        if "--scheduled" in sys.argv:
            win32event.SetEvent(signal)
        elif "--login" not in sys.argv:
            ctypes.windll.user32.MessageBoxW(None, tr("已有日常窗口，请从任务栏切回。"), tr("五游日常"), 64)
        return
    win = tk.Tk()
    panel = Panel(win, "--auto" in sys.argv)
    panel.signal = signal
    if "--scheduled" in sys.argv:
        win32event.SetEvent(signal)
    win.mainloop()
    if panel.restart:
        kernel.CloseHandle(ctypes.c_void_p(mutex))
        subprocess.Popen([sys.executable, str(Path(__file__).resolve())],creationflags=subprocess.CREATE_NO_WINDOW)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        ctypes.windll.user32.MessageBoxW(None, str(error), tr("五游日常启动错误"), 16)
