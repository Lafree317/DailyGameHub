"""Bilingual client editor. Saves panel preferences outside the source tree."""
from copy import deepcopy
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import clients
import locale_ui as ui
from profiles import JOBS


def show(panel, label, button):
    if panel.busy or panel.dialog:
        return
    panel.disarm()
    en = ui.language == "en"
    def t(zh, english):
        return english if en else zh
    box = panel.dialog = tk.Toplevel(panel.win, bg="#EFF3F8")
    box.title(t("区服与路径", "Clients"))
    box.transient(panel.win)
    box.resizable(False,False)
    data = deepcopy(clients.CONFIG)
    font = ("Microsoft YaHei UI",10)
    label(box,t("区服与路径","Clients"),16,bold=True).pack(anchor="w",padx=22,pady=(16,6))
    label(box,t("每款游戏单独设置。留空的游戏可稍后配置。","Set up each game separately. You can leave unused games blank."),10).pack(anchor="w",padx=22)
    form = tk.Frame(box,bg="white",padx=18,pady=16)
    form.pack(fill="x",padx=22,pady=12)
    games = ttk.Combobox(form,values=[ui.tr(j.name) for j in JOBS],state="readonly",font=font,width=26)
    games.grid(row=0,column=0,sticky="w")
    games.current(0)
    regions = ttk.Combobox(form,state="readonly",font=font,width=22)
    regions.grid(row=0,column=1,sticky="e")
    fields = {}
    titles = {}
    buttons = {}
    key = JOBS[0].key

    def browse(field):
        if field == "helper":
            value = filedialog.askdirectory(parent=box)
        else:
            value = filedialog.askopenfilename(parent=box,filetypes=[("Windows EXE","*.exe")])
        if value:
            fields[field].set(value)

    for i,field in enumerate(("game","helper","launcher")):
        titles[field]=label(form,"",10,bold=True)
        titles[field].grid(row=2*i+1,column=0,columnspan=2,sticky="w",pady=(16,4))
        var = fields[field] = tk.StringVar(box)
        entry = ttk.Entry(form,textvariable=var,font=font,width=55)
        entry.grid(row=2*i+2,column=0,columnspan=2,sticky="ew",ipady=4)
        buttons[field]=button(form,t("浏览","Browse"),lambda f=field:browse(f))
        buttons[field].grid(row=2*i+2,column=2,padx=(10,0))
    titles["helper"].config(text=t("助手所在文件夹","Assistant folder"))
    titles["launcher"].config(text=t("启动器程序（崩铁可选，终末地必填）","Launcher executable (optional for Star Rail, required for Endfield)"))

    def caption(event=None):
        code = clients.choices(key)[regions.current()]
        name = clients.default_exe(key,code)
        titles["game"].config(text=t("游戏程序","Game executable")+"  ·  "+name)

    def capture():
        data[key] = {k:v.get().strip().strip('"') for k,v in fields.items()}
        data[key]["region"] = clients.choices(key)[regions.current()]

    def select(event=None):
        nonlocal key
        if event:
            capture()
        key = JOBS[games.current()].key
        codes = clients.choices(key)
        regions.config(values=[clients.REGIONS[c][int(en)] for c in codes])
        regions.current(codes.index(data[key]["region"]))
        caption()
        for field,var in fields.items():
            var.set(data[key][field])
        for item in form.grid_slaves(row=6):
            item.config(state="normal" if clients.GAMES[key].launcher != "none" else "disabled")

    games.bind("<<ComboboxSelected>>",select)
    regions.bind("<<ComboboxSelected>>",caption)
    select()
    label(box,t("请选择对应区服的游戏程序，并在助手内确认相同区服、路径与登录账号。\n保存后重启面板。不会修改已有助手配置或切换游戏账号。",
                "Choose the matching game client. Check region, paths and account in the assistant.\nSaving restarts the panel. Existing assistant settings and accounts are unchanged."),
          9,"#536785",justify="left").pack(anchor="w",padx=22)
    def close():
        panel.dialog = None
        box.destroy()

    def save():
        capture()
        try:
            clients.save(data)
        except (ValueError,OSError) as exc:
            messagebox.showerror(t("无法保存","Unable to save"),str(exc),parent=box)
            return
        close()
        if data != clients.CONFIG:
            panel.restart = True
            panel.win.destroy()

    box.protocol("WM_DELETE_WINDOW",close)
    box.bind("<Escape>",lambda e: close())
    footer = tk.Frame(box,bg=box["bg"])
    footer.pack(fill="x",padx=22,pady=16)
    button(footer,t("保存并重启面板","Save and restart"),save,True).pack(side="right")
    button(footer,"取消",close).pack(side="right",padx=10)
    box.geometry(f"+{panel.win.winfo_rootx()+24}+{panel.win.winfo_rooty()+30}")
    box.grab_set()
