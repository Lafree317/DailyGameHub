"""Per-user client choices. No game or assistant binaries live in the repository."""
import json
import os
from pathlib import Path

ROOT = Path(os.environ["LOCALAPPDATA"]) / "TriDaily"
FILE = ROOT / "clients.json"
KEYS = ("GI", "HSR", "ZZZ", "AK", "END")
FOLDERS = ("BGI/BetterGI", "March/March7thAssistant_full", "ZZZ", "MAA", "MaaEnd")
BINARIES = ("YuanShen.exe", "StarRail.exe", "ZenlessZoneZero.exe", "Arknights.exe", "Endfield.exe")
REGIONS = {"cn": ("国服", "CN"), "global": ("国际服", "Global"),
           "asia": ("国际服 · 亚洲", "Global · Asia"), "us": ("国际服 · 美洲", "Global · Americas"),
           "eu": ("国际服 · 欧洲", "Global · Europe"), "twhkmo": ("国际服 · 港澳台", "Global · TW/HK/MO")}
OFFSETS = {"cn":8, "asia":8, "us":-5, "eu":1, "twhkmo":8}


def choices(key):
    return tuple(OFFSETS) if key == "ZZZ" else ("cn", "global")


def default_exe(key, region):
    if key == "GI" and region == "global":
        return "GenshinImpact.exe"
    return BINARIES[KEYS.index(key)]


def defaults():
    return {key:dict(region="cn", game="", launcher="", helper=str(ROOT/folder))
            for key,folder in zip(KEYS,FOLDERS)}


def validate(data):
    for key in KEYS:
        item = data[key]
        if item["region"] not in choices(key):
            raise ValueError(key + " · Invalid region")
        for field in ("game", "launcher", "helper"):
            value = item[field]
            if not isinstance(value,str):
                raise ValueError(key + " · Invalid path")
            if field != "helper" and not value:
                continue
            path = Path(value)
            if not path.is_absolute() or not path.name:
                raise ValueError(key + " · " + field + " · Use an absolute path")
            if field != "helper" and path.suffix.lower() != ".exe":
                raise ValueError(key + " · Select an .exe file")
            if field == "helper" and (path.suffix.lower()==".exe" or path.is_file()):
                raise ValueError(key + " · Select the assistant folder")
        if item["game"] and key == "GI" and Path(item["game"]).name.lower() != default_exe(key,item["region"]).lower():
            raise ValueError("GI · " + default_exe(key,item["region"]))
    folders = [Path(data[k]["helper"]).resolve() for k in KEYS]
    if len(set(folders)) != len(KEYS):
        raise ValueError("Use a separate folder for each assistant")


def load():
    if not FILE.exists():
        return defaults()
    cfg = json.loads(FILE.read_text(encoding="utf-8-sig"))
    validate(cfg)
    return cfg


def save(cfg):
    validate(cfg)
    FILE.parent.mkdir(parents=True,exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding="utf8")
    tmp.replace(FILE)


CONFIG = load()


def game(key):
    row = CONFIG[key]
    return Path(row["game"]) if row["game"] else ROOT/"unconfigured"/default_exe(key,row["region"])


def region(key):
    return REGIONS[CONFIG[key]["region"]][0]
