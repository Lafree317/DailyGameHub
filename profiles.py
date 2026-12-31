"""本机五套独立的助手配置。只初始化缺失文件，不覆盖助手中已保存的设置。"""
import endfield
import json
from pathlib import Path
import re
from dataclasses import dataclass
import yaml

from catalog import GAMES
from clients import CONFIG, ROOT, game, region
LOG = ROOT / "logs"


def home(key):
    return Path(CONFIG[key]["helper"])


B = home("GI")
M = home("HSR")
Z = home("ZZZ")
A = home("AK")
E = home("END")
ZZZ_REGION = CONFIG["ZZZ"]["region"]
BGI = B / "User/config.json"
FLOW = B / "User/OneDragon/TriDaily.json"
MARCH = M / "userdata/config.yaml"
ACCOUNT = Z / "config/01/game_account.yml"
GROUP = ACCOUNT.parent / "one_dragon"
ZAPPS = ["daily_signin", "random_play", "coffee", "charge_plan",
         "engagement_reward", "city_fund", "email"]
TASKS = ["合成树脂", "领取每日奖励", "领取邮件"]
M_SAFE_OFF = ("use_reserved_trailblaze_power", "use_fuel", "prefer_fuel_tickets",
              "fuel_ticket_batch_enable", "break_down_level_four_relicset",
              "relic_bag_cleanup_enable", "relic_bag_cleanup_smart_discard_enable",
              "weekly_relic_smart_discard_enable", "asset_ember_special_pass_enable",
              "asset_ember_regular_pass_enable", "asset_ember_tracks_of_destiny_enable")


@dataclass(frozen=True)
class Job:
    key: str
    name: str
    region: str
    game: Path
    exe: Path
    args: tuple
    gui: Path
    icon: str
    description: str
    gui_args: tuple = ()


    def command(self, *, settings=False):
        if settings:
            return [self.gui, *self.gui_args]
        return [self.exe, *self.args]


def make_job(key):
    spec = GAMES[key]
    folder = home(key)
    icon = ROOT / spec.icon if Path(spec.icon).parent == Path(".") else spec.icon
    return Job(
        key=key, name=spec.name, region=region(key), game=game(key),
        exe=folder / spec.assistant, args=spec.args,
        gui=folder / (spec.settings_exe or spec.assistant), gui_args=spec.settings_args,
        icon=str(icon), description=spec.description,
    )


BY_KEY = {key: make_job(key) for key in GAMES}
JOBS = tuple(BY_KEY.values())
GI = BY_KEY["GI"]
HSR = BY_KEY["HSR"]
ZZZ = BY_KEY["ZZZ"]
AK = BY_KEY["AK"]
END = BY_KEY["END"]
END_CONFIG = E / "config/mxu-MaaEnd.json"


def read(path):
    text = path.read_text(encoding="utf-8-sig")
    return json.loads(text) if path.suffix == ".json" else yaml.safe_load(text)


def create(path, content):
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(content, str):
        content = (json.dumps(content, indent=2, ensure_ascii=False) if path.suffix == ".json"
                   else yaml.safe_dump(content, sort_keys=False, allow_unicode=True))
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(content)


def initialize(job=None):
    if job is None:
        for item in JOBS:
            initialize(item)
        return
    if not job.exe.is_file():
        raise FileNotFoundError(job.exe)
    setup = INITIALIZERS.get(job.key)
    if setup:
        setup()


def init_gi():
    create(BGI, {"genshinStartConfig": {"installPath": str(GI.game), "linkedStartEnabled": True,
                                         "autoEnterGameEnabled": True},
                 "selectedOneDragonFlowConfigName": "TriDaily"})
    tasks = {f"task{i}": name for i, name in enumerate(TASKS)}
    create(FLOW, {"Name": "TriDaily", "TaskDefinitions": tasks, "TaskOrder": list(tasks),
                  "TaskEnabledList": dict.fromkeys(tasks, True), "MinResinToKeep": 0,
                  "CraftingBenchCountry": "枫丹", "AdventurersGuildCountry": "枫丹",
                  "CompletionAction": "关闭游戏和软件"})


def init_zzz():
    create(Z / "config/env.yml", {"auto_update_code": False})
    create(ACCOUNT, {"game_region": ZZZ_REGION, "game_path": str(ZZZ.game), "game_language": "cn"})
    create(GROUP / "_group.yml", {"app_list": [{"app_id": a, "enabled": True} for a in ZAPPS]})
    create(GROUP / "daily_signin.yml", {"selected_sign": "scratch_card"})
    create(GROUP / "charge_plan.yml", {
        "loop": True, "restore_charge": "不使用", "plan_list": [
            {"tab_name": "训练", "category_name": "实战模拟室", "mission_type_name": "基础材料",
             "mission_name": "调查专项", "auto_battle_config": "全配队通用", "predefined_team_idx": -1,
             "card_num": "默认数量", "run_times": 0, "plan_times": 1}]})


def init_hsr():
    if MARCH.exists():
        return
    example = (M / "assets/config/config.example.yaml").read_text(encoding="utf-8-sig")
    values = {**dict.fromkeys(M_SAFE_OFF, False), "game_path": str(HSR.game),
              "launcher_path": CONFIG["HSR"]["launcher"],
              "power_enable": True, "start_game_timeout": 60, "auto_set_game_path_enable": False,
              "pause_after_success": False, "exit_after_failure": True, "telemetry_enable": False,
              "reward_redemption_code_enable": False, "daily_material_enable": False,
              "after_finish": "Exit", "activity_enable": False}
    for key, value in values.items():
        example, count = re.subn("^" + key + r":.*$", lambda _: key + ": " +
                                 json.dumps(value, ensure_ascii=False), example, flags=re.M)
        if count != 1:
            raise ValueError("三月七配置模板已变更，请检查 " + key)
    create(MARCH, example)


def validate(job):
    if not job.game.is_file():
        raise ValueError("游戏路径未设置或无效，请打开「区服与路径」 " + job.name)
    for p in {job.exe, job.gui}:
        if not p.is_file():
            raise ValueError("找不到 " + str(p))
    VALIDATORS[job.key](job)


def validate_end(job):
    for path in (endfield.LAUNCHER, E / "agent/go-service.exe", E / "agent/cpp-algo.exe",
                 E / "interface.json", END_CONFIG):
        if not path.is_file():
            raise ValueError("终末地缺少 " + str(path))
    endfield.validate_config(read(END_CONFIG))


def validate_ak(job):
    cfg = read(A / "config/gui.new.json")
    gui = cfg["Configurations"][cfg["Current"]]["Gui"]
    start = gui["StartUpSettings"]
    client = gui["RuntimeSettings"].get("ClientType")
    if client and (client in ("Official","Bilibili")) != (CONFIG["AK"]["region"]=="cn"):
        raise ValueError("MAA · 请核对客户端区服")
    if (Path(start["PcClientPath"]) != job.game or not start["StartPcClient"]
            or not start["RunDirectly"] or gui["ConnectSettings"]["Config"]!="PC"
            or not {"ExitSelf","ExitPCClient"} <= set(gui["PostActions"].replace(" ","").split(","))):
        raise ValueError("MAA · 请核对 PC 路径、自动启动及完成后退出游戏和助手")


def validate_gi(job):
    flow = read(FLOW)
    cfg = read(BGI)["genshinStartConfig"]
    if Path(cfg["installPath"]) != job.game or not cfg.get("linkedStartEnabled", True):
        raise ValueError("请检查 BetterGI 的启动路径与联动启动")
    enabled = [flow["TaskDefinitions"][k] for k in flow["TaskOrder"] if flow["TaskEnabledList"][k]]
    if (flow["CompletionAction"] != "关闭游戏和软件" or not enabled
            or set(enabled) - set(TASKS) or flow["Name"] != "TriDaily"):
        raise ValueError("请检查 BetterGI 的 TriDaily 任务和结束操作，已阻止运行")


def validate_hsr(job):
    cfg = read(MARCH)
    if Path(cfg["game_path"]) != job.game or cfg.get("cloud_game_enable"):
        raise ValueError("请检查三月七本地游戏路径")
    if any(cfg.get(k, False) for k in M_SAFE_OFF):
        raise ValueError("请关闭三月七的体力补充、道具兑换及遗器清理")


def validate_zzz(job):
    for rel in ("assets/game_data/compendium_data.yml", "config/auto_battle/全配队通用.sample.yml",
                "assets/models/onnx_ocr"):
        if not (Z / rel).exists():
            raise ValueError("绝区零缺少资源 " + rel)
    cfg = read(ACCOUNT)
    if Path(cfg["game_path"]) != job.game or cfg["game_region"] != ZZZ_REGION:
        raise ValueError("请检查一条龙实例 01 的游戏路径和区服设置")
    items = read(GROUP / "_group.yml")["app_list"]
    enabled = [i["app_id"] for i in items if i["enabled"]]
    if not enabled or set(enabled) - set(ZAPPS):
        raise ValueError("一条龙任务范围已更改，请检查勾选项")
    if read(GROUP / "charge_plan.yml").get("restore_charge", "不使用") != "不使用":
        raise ValueError("请关闭一条龙的储蓄电量和以太电池补充")


INITIALIZERS = {
    "GI": init_gi,
    "HSR": init_hsr,
    "ZZZ": init_zzz,
    "END": lambda: create(END_CONFIG, endfield.config()),
}
VALIDATORS = {
    "GI": validate_gi,
    "HSR": validate_hsr,
    "ZZZ": validate_zzz,
    "AK": validate_ak,
    "END": validate_end,
}


if __name__ == "__main__":
    initialize()
    for job in JOBS:
        validate(job)
        print(job.name, job.game, job.exe, job.args)
