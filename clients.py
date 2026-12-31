"""Per-user client choices. No game or assistant binaries live in the repository."""
import json
import os
from pathlib import Path

from catalog import GAMES
from storage import save_json

ROOT = Path(os.environ["LOCALAPPDATA"]) / "TriDaily"
FILE = ROOT / "clients.json"
KEYS = tuple(GAMES)
REGIONS = {"cn": ("国服", "CN"), "global": ("国际服", "Global"),
           "asia": ("国际服 · 亚洲", "Global · Asia"), "us": ("国际服 · 美洲", "Global · Americas"),
           "eu": ("国际服 · 欧洲", "Global · Europe"), "twhkmo": ("国际服 · 港澳台", "Global · TW/HK/MO")}
OFFSETS = {"cn":8, "asia":8, "us":-5, "eu":1, "twhkmo":8}


def choices(key):
    return GAMES[key].regions


def default_exe(key, region):
    spec = GAMES[key]
    if region == "global" and spec.global_binary:
        return spec.global_binary
    return spec.binary


def defaults():
    return {
        key: dict(region=spec.regions[0], game="", launcher="", helper=str(ROOT / spec.folder))
        for key, spec in GAMES.items()
    }


def paths_selected(key):
    row = CONFIG[key]
    return bool(row["game"] and (GAMES[key].launcher != "required" or row["launcher"]))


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
        if item["game"] and GAMES[key].global_binary and Path(item["game"]).name.lower() != default_exe(key,item["region"]).lower():
            raise ValueError(key + " · " + default_exe(key,item["region"]))
    folders = [Path(data[k]["helper"]).resolve() for k in KEYS]
    if len(set(folders)) != len(KEYS):
        raise ValueError("Use a separate folder for each assistant")


def load():
    if not FILE.exists():
        return defaults()
    cfg = json.loads(FILE.read_text(encoding="utf-8-sig"))
    # Older installations lack newly added games. Keep every existing choice intact.
    if not isinstance(cfg, dict):
        raise ValueError("Invalid clients.json")
    cfg = {**defaults(), **cfg}
    validate(cfg)
    return cfg


def save(cfg):
    validate(cfg)
    save_json(FILE, cfg)


CONFIG = load()


def game(key):
    row = CONFIG[key]
    return Path(row["game"]) if row["game"] else ROOT/"unconfigured"/default_exe(key,row["region"])


def region(key):
    return REGIONS[CONFIG[key]["region"]][0]
