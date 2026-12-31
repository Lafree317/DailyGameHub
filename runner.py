"""按顺序执行。每次启动前检查冲突，只有本次启动的助手可以被停止。"""
from datetime import datetime, timedelta, timezone
import json
import subprocess
import time
import psutil
import endfield
from clients import OFFSETS, CONFIG
from profiles import JOBS, GI, HSR, ZZZ, END, M, B, ACCOUNT, GROUP, LOG, validate, read


def command(job):
    return [job.exe, *job.args]


def march_ready():
    result = subprocess.run([HSR.exe, "--status"], cwd=M, capture_output=True,
                            creationflags=subprocess.CREATE_NO_WINDOW, timeout=25, check=True)
    status = json.loads(result.stdout)
    return status["first_run_completed"] is True


def processes():
    return {p.info["name"].lower() for p in psutil.process_iter(["name"]) if p.info["name"]}


def occupied():
    blocked = {p.name.lower() for j in JOBS for p in [j.game, j.exe, j.gui]}
    blocked.update(["march7th assistant.exe", "onedragon-launcher.exe"])
    return sorted(processes() & blocked)


def bgi_logs():
    return {p: p.stat().st_size for p in (B / "log").glob("better-genshin-impact*.log")}


def bgi_result(old):
    lines = []
    for path, size in bgi_logs().items():
        with path.open("rb") as f:
            offset = old.get(path, 0)
            f.seek(offset if offset <= size else 0)
            lines.append(f.read().decode("utf-8", "replace"))
    text = "\n".join(lines)
    if "一条龙和配置组任务结束" not in text:
        return "未见结束记录"
    if any(t in text for t in ("[ERR]", "[FTL]", "未完成或者已领取", "执行失败", "无需合成浓缩树脂")):
        return "需核对领奖"
    return "流程结束"


def reset_at(now,region):
    local = now.astimezone(timezone(timedelta(hours=OFFSETS[region])))
    return (local - timedelta(hours=4)).replace(hour=4, minute=0, second=0, microsecond=0)


def zzz_result(start):
    reset = reset_at(datetime.now(timezone.utc),CONFIG["ZZZ"]["region"])
    fresh = False
    for item in read(GROUP / "_group.yml")["app_list"]:
        if not item["enabled"]:
            continue
        path = ACCOUNT.parent / "app_run_record" / (item["app_id"] + ".yml")
        record = read(path) if path.exists() else {}
        if record.get("run_status") != 1 or record.get("run_time_float", 0) < reset.timestamp():
            return "有项目待核对"
        fresh |= record["run_time_float"] >= start
    return "流程结束" if fresh else "未见新记录"


def wait_free(cancel, seconds=25):
    end = time.monotonic() + seconds
    while active := occupied():
        if time.monotonic() >= end or cancel.wait(1):
            return active
    return []


def run_one(job, cancel, log, notify):
    validate(job)
    if active := occupied():
        raise RuntimeError("请先退出 " + "、".join(active))
    if cancel.is_set():
        return "已取消"
    before = bgi_logs() if job == GI else None
    started = time.time()
    deadline = time.monotonic() + 60 * 60
    saw_game = False
    log("启动 " + job.name + "  " + " ".join(job.args))
    notify(job, "正在启动")
    # 原版助手各自写详细日志。这里不收集控制台中的账号、路径或截图。
    with subprocess.Popen(command(job), cwd=job.exe.parent,
                          creationflags=subprocess.CREATE_NO_WINDOW,
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL) as proc:
        while proc.poll() is None:
            if cancel.wait(1) or time.monotonic() >= deadline:
                reason = "已停止" if cancel.is_set() else "超时停止"
                if job == HSR:
                    try:
                        subprocess.run([HSR.exe, "--control", "current", "stop"], cwd=M,
                                       capture_output=True, timeout=8, creationflags=subprocess.CREATE_NO_WINDOW)
                        proc.wait(timeout=6)
                    except (OSError, subprocess.TimeoutExpired):
                        pass
                if proc.poll() is None:
                    proc.terminate()
                cancel.set()
                return reason
            if not saw_game and job.game.name.lower() in processes():
                saw_game = True
                notify(job, "执行中")
        code = proc.returncode
    log(f"{job.name} 助手退出码 {code}，检测到游戏进程 {saw_game}")
    if job == HSR and code == 3:
        return "待首次确认"
    if code:
        return f"退出码 {code}"
    if job == GI:
        return bgi_result(before)
    if job == ZZZ:
        return zzz_result(started)
    if job == END:
        return endfield.result(job.exe.parent, started)
    return "流程结束" if saw_game else "未检测到游戏"


def run_queue(jobs, cancel, notify, message):
    LOG.mkdir(parents=True, exist_ok=True)
    path = LOG / (datetime.now().strftime("%Y%m%d-%H%M%S") + ".txt")

    def log(line):
        with path.open("a", encoding="utf-8") as f:
            f.write(datetime.now().strftime("%H:%M:%S  ") + line + "\n")
        message(line)

    results = []
    for job in jobs:
        if cancel.is_set():
            break
        try:
            result = run_one(job, cancel, log, notify)
        except Exception as ex:
            log(job.name + "  " + str(ex))
            result = "启动或检查异常"
        results.append(result)
        notify(job, result)
        log(job.name + "  " + result)
        if cancel.is_set():
            break
        if active := wait_free(cancel):
            log("队列暂停，仍有进程在运行  " + "、".join(active))
            return "请退出游戏或助手，再勾选剩余项目运行"
    if cancel.is_set():
        return "已停止队列，未强制结束游戏。请检查屏幕上的游戏。"
    if any(r != "流程结束" for r in results):
        return "队列结束，部分任务请查看日志核对"
    return "队列结束，请在游戏内核对奖励"
