"""当前用户的 Windows 交互式登录和每日任务。"""
from datetime import datetime, timedelta
import json
from pathlib import Path
import re
import subprocess
import sys
from profiles import JOBS, ROOT, read

FILE = ROOT / "settings.json"
DEFAULT = dict(language="zh", startup=False, daily=False, time="08:00",
               games=[j.name for j in JOBS])
OWNER = "TriDaily desktop panel"
SIGNAL = r"Local\TriDailyScheduledRun"


def validate(cfg):
    if cfg["language"] not in ("zh","en") or any(type(cfg[k]) != bool for k in ("startup","daily")):
        raise ValueError("设置无效")
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", cfg["time"], re.ASCII):
        raise ValueError("请输入 24 小时制时间，例如 08:30")
    games = cfg["games"]
    if not isinstance(games,list) or any(name not in DEFAULT["games"] for name in games):
        raise ValueError("设置无效")
    if cfg["daily"] and not games:
        raise ValueError("请至少选择一款定时游戏")


def load():
    try:
        cfg = read(FILE)
        validate(cfg)
        return cfg
    except (OSError, ValueError, KeyError, TypeError):
        return dict(DEFAULT)


def unlocked():
    try:
        return _interactive_desktop()
    except Exception:
        return False


def _interactive_desktop():
    import ctypes as c
    import win32ts
    import os
    session = win32ts.ProcessIdToSessionId(os.getpid())
    if win32ts.WTSQuerySessionInformation(None,session,win32ts.WTSConnectState) != win32ts.WTSActive:
        return False
    api = c.windll.user32
    api.OpenInputDesktop.restype = c.c_void_p
    desktop = api.OpenInputDesktop(0, False, 1)
    if not desktop:
        return False
    try:
        name = c.create_unicode_buffer(256)
        size = c.c_uint()
        return bool(api.GetUserObjectInformationW(c.c_void_p(desktop), 2, name, c.sizeof(name),
                                                   c.byref(size))) and name.value.lower() == "default"
    finally:
        api.CloseDesktop(c.c_void_p(desktop))


def connect():
    import win32api, win32security, win32com.client
    token = win32security.OpenProcessToken(win32api.GetCurrentProcess(), 8)
    sid = win32security.ConvertSidToStringSid(win32security.GetTokenInformation(token,1)[0])
    service = win32com.client.Dispatch("Schedule.Service")
    service.Connect()
    return service, service.GetFolder("\\"), sid


def definition(service, sid, kind, cfg):
    task = service.NewTask(0)
    task.RegistrationInfo.Description = OWNER
    task.Principal.UserId = sid
    task.Principal.LogonType = 3  # InteractiveToken
    task.Principal.RunLevel = 1
    settings = task.Settings
    settings.StartWhenAvailable = False
    settings.WakeToRun = False
    settings.DisallowStartIfOnBatteries = False
    settings.StopIfGoingOnBatteries = False
    settings.ExecutionTimeLimit = "PT0S"
    settings.MultipleInstances = 0  # 常驻面板接收后续日期的通知，互斥锁负责单实例
    if kind == "daily":
        trigger = task.Triggers.Create(2)
        trigger.DaysInterval = 1
        now = datetime.now()
        hour, minute = map(int,cfg["time"].split(":"))
        at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if at <= now:
            at += timedelta(days=1)
        trigger.StartBoundary = at.isoformat()
        flag = "--scheduled"
    else:
        trigger = task.Triggers.Create(9)
        trigger.UserId = sid
        flag = "--login"
    action = task.Actions.Create(0)
    script = Path(__file__).resolve().with_name("daily.py")
    action.Path = str(Path(sys.executable).with_name("pythonw.exe"))
    action.Arguments = subprocess.list2cmdline([str(script), flag])
    action.WorkingDirectory = str(script.parent)
    return task


def sync(cfg, undo):
    service, folder, sid = connect()
    names = {t.Name:t for t in folder.GetTasks(1) if t.Name.startswith("TriDaily-")}
    for kind in ("startup","daily"):
        name = f"TriDaily-{sid}-{kind}"
        old = names.get(name)
        if old and old.Definition.RegistrationInfo.Description != OWNER:
            raise RuntimeError("任务名称冲突，已保留原任务")
        if not cfg[kind] and not old:
            continue
        xml = old.Xml if old else None
        if cfg[kind]:
            task = definition(service,sid,kind,cfg)
            folder.RegisterTaskDefinition(name,task,6,sid,None,3)
        else:
            folder.DeleteTask(name,0)
        undo.append((folder,name,xml,sid))


def save(cfg):
    validate(cfg)
    FILE.parent.mkdir(parents=True,exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    undo = []
    try:
        tmp.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding="utf8")
        prev = load()
        if any(state[k] for state in (prev,cfg) for k in ("startup","daily")):
            sync(cfg,undo)
        tmp.replace(FILE)
    except Exception:
        for folder,name,xml,sid in reversed(undo):
            if xml:
                folder.RegisterTask(name,xml,6,sid,None,3)
            else:
                folder.DeleteTask(name,0)
        raise
    finally:
        tmp.unlink(missing_ok=True)
