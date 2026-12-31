"""按需补装经过校验的官方便携包。下载缓存与安装目录分离。"""
import hashlib
import json
import os
import re
from urllib.parse import urlsplit
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import profiles as p

SYSTEM = Path(os.environ["SystemRoot"]) / "System32"
CACHE = p.ROOT / "downloads"


def validate_package(item):
    url = urlsplit(item["url"])
    if (url.scheme != "https" or url.netloc != "github.com" or url.query or url.fragment
            or not re.fullmatch(r"/[\w.-]+/[\w.-]+/releases/download/[\w.+-]+/[\w.+-]+\.(zip|7z)", url.path)
            or not re.fullmatch(r"[a-f0-9]{64}", item["sha256"])
            or type(item["size"]) is not int or item["size"] <= 0):
        raise ValueError("Invalid release entry in packages.json")


def packages():
    entries = json.loads(Path(__file__).with_name("packages.json").read_text(encoding="utf8"))
    if entries.keys() != p.BY_KEY.keys():
        raise ValueError("packages.json and catalog.py must contain the same game keys")
    for item in entries.values():
        validate_package(item)
    return {p.BY_KEY[key]: item for key, item in entries.items()}


PACKAGES = packages()
REQUIRED = {job: p.GAMES[job.key].required for job in p.JOBS}


class Cancelled(Exception):
    pass


def check(cancel):
    if cancel.is_set():
        raise Cancelled()


def missing(job, home=None):
    home = home or job.gui.parent
    return (not (home / job.gui.name).is_file() or not (home / job.exe.name).is_file()
            or any(not (home / rel).exists() for rel in REQUIRED[job]))


def run(args, cancel, progress=None, timeout=1800):
    stop = time.monotonic() + timeout
    check(cancel)
    with subprocess.Popen(args, creationflags=subprocess.CREATE_NO_WINDOW,
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL) as proc:
        try:
            while proc.poll() is None:
                if cancel.wait(.25):
                    raise Cancelled()
                if time.monotonic() >= stop:
                    raise TimeoutError("操作超时，请重试")
                if progress:
                    progress()
            check(cancel)
            return proc.returncode
        finally:
            if proc.poll() is None:
                proc.kill()


def fetch(item, cancel, report):
    url, size = item["url"], item["size"]
    CACHE.mkdir(parents=True, exist_ok=True)
    archive = CACHE / url.split("/")[-1]
    def length():
        return archive.stat().st_size if archive.exists() else 0
    def progress():
        n = length()
        report(f"下载中  {n/size:.0%}    {n/1048576:.1f} / {size/1048576:.1f} MB")
    if length() > size:
        archive.unlink()
    if length() < size:
        if shutil.disk_usage(CACHE).free < size - length():
            raise OSError("下载缓存空间不足，请清理 C 盘")
        progress()
        args = [SYSTEM / "curl.exe", "-q", "--proto", "=https", "-fsSL",
                "--retry", "2", "--connect-timeout", "15", "--speed-limit", "1024",
                "--speed-time", "45", "--max-filesize", str(size), "-C", "-",
                "-o", archive, url]
        code = run(args, cancel, progress)
        if code == 33:  # 远端不支持续传
            archive.unlink(missing_ok=True)
            code = run(args, cancel, progress)
        if code or length() != size:
            raise OSError(f"下载未完成（curl {code}），请检查网络和磁盘后再点设置续传")
    report("校验官方发布包 SHA-256")
    digest = hashlib.sha256()
    with archive.open("rb") as src:
        while block := src.read(2**20):
            check(cancel)
            digest.update(block)
    if digest.hexdigest() != item["sha256"]:
        archive.unlink()
        raise ValueError("安装包校验失败，已丢弃。请重新点击设置下载")
    return archive


def merge(src, dest, last):
    # Windows rename 不替换已存在的目标。先放依赖，最后放入口程序。
    if dest.is_symlink() or dest.is_junction():
        raise ValueError("安装路径包含链接，已停止：" + str(dest))
    if not dest.exists():
        src.rename(dest)
    elif src.is_dir() and dest.is_dir():
        for child in sorted(src.iterdir(), key=lambda x: x.name.lower() in last):
            merge(child, dest / child.name, last)
    elif src.is_dir() != dest.is_dir():
        raise ValueError("安装目录文件冲突：" + str(dest))


def install(job, cancel, report):
    if not missing(job):
        return
    item = PACKAGES[job]
    dest = job.gui.parent
    dest.parent.mkdir(parents=True, exist_ok=True)
    check(cancel)
    archive = fetch(item, cancel, report)
    check(cancel)
    if shutil.disk_usage(dest.parent).free < item["size"]:
        raise OSError("目标盘空间不足，无法解压")
    report("正在解压已验证的安装包")
    with tempfile.TemporaryDirectory(prefix=".daily-", dir=dest.parent) as tmp:
        stage = Path(tmp)
        if run([SYSTEM / "tar.exe", "-xf", archive, "-C", stage], cancel, timeout=900):
            raise OSError("解压失败，请检查磁盘空间或 Windows 的 tar.exe")
        roots = [home for home in [stage, *stage.iterdir()]
                 if home.is_dir() and not missing(job, home)]
        if len(roots) != 1:
            raise ValueError("安装包目录结构异常，未安装")
        check(cancel)
        report("正在补齐文件，保留已有配置")
        merge(roots[0], dest, {job.gui.name.lower(), job.exe.name.lower()})
    if missing(job):
        raise OSError("缺少助手文件，请检查安装目录和安全软件记录")
    p.initialize(job)
    try:
        archive.unlink()
    except OSError:
        pass
