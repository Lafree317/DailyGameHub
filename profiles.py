"""本机五套独立的助手配置。只初始化缺失文件，不覆盖助手中已保存的设置。"""
import endfield
import json
from pathlib import Path
import re
from dataclasses import dataclass
import yaml

from clients import CONFIG, ROOT, game, region
LOG = ROOT / "logs"
B, M, Z, A, E = (Path(CONFIG[k]["helper"]) for k in ("GI","HSR","ZZZ","AK","END"))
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
    name: str
    region: str
    game: Path
    exe: Path
    args: tuple
    gui: Path
    icon: str
    description: str
    gui_args: tuple = ()


GI = Job("原神", region("GI"), game("GI"),
         B / "BetterGI.exe", ("startOneDragon", "TriDaily"), B / "BetterGI.exe",
         "miHoYo/HYP/1_1/ico/hk4e_cn.ico", "BetterGI   ·   浓缩树脂、历练点、派遣与纪行")
HSR = Job("崩坏：星穹铁道", region("HSR"), game("HSR"),
          M / "m7a.exe", ("routine", "--non-interactive", "--after-finish", "Exit"),
          M / "March7th Launcher.exe", "miHoYo/HYP/1_1/ico/hkrpg_cn.ico",
          "三月七助手   ·   回忆之蕾、每日实训与委托")
ZZZ = Job("绝区零", region("ZZZ"), game("ZZZ"),
          Z / "OneDragon-RuntimeLauncher.exe", ("--onedragon", "--instance", "1", "--close-game"),
          Z / "OneDragon-RuntimeLauncher.exe", "Cognosphere/HYP/1_0/ico/nap_global.ico",
          "一条龙   ·   签到、营业、咖啡、调查专项与活跃奖励")
AK = Job("明日方舟", region("AK"), game("AK"),
         A / "MAA.exe", (), A / "MAA.exe", str(ROOT / "arknights.ico"),
         "MAA   ·   执行当前配置，完成后退出", ("--skip-startup-auto-run",))
END_CONFIG = E / "config/mxu-MaaEnd.json"
END = Job("明日方舟：终末地", region("END"), game("END"),
          E / "MaaEnd.exe", ("--autostart", "--instance", endfield.INSTANCE, "--quit-after-run"),
          E / "MaaEnd.exe", str(ROOT / "endfield.ico"),
          "MaaEnd   ·   干员经验五级、帝江号、好友与领奖")
JOBS = (GI, HSR, ZZZ, AK, END)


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
    if job == END:
        create(END_CONFIG, endfield.config())
    elif job == GI:
        init_gi()
    elif job == ZZZ:
        init_zzz()
    elif job == HSR and not MARCH.exists():
        init_hsr()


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
    for p in (job.exe, job.game, job.gui):
        if not p.is_file():
            raise ValueError("找不到 " + str(p))
    if job == END:
        for path in (endfield.LAUNCHER, E / "agent/go-service.exe", E / "agent/cpp-algo.exe",
                     E / "interface.json", END_CONFIG):
            if not path.is_file():
                raise ValueError("终末地缺少 " + str(path))
        endfield.validate_config(read(END_CONFIG))
    elif job == AK:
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
    elif job == GI:
        flow = read(FLOW)
        cfg = read(BGI)["genshinStartConfig"]
        if Path(cfg["installPath"]) != job.game or not cfg.get("linkedStartEnabled", True):
            raise ValueError("请检查 BetterGI 的启动路径与联动启动")
        enabled = [flow["TaskDefinitions"][k] for k in flow["TaskOrder"] if flow["TaskEnabledList"][k]]
        if (flow["CompletionAction"] != "关闭游戏和软件" or not enabled
                or set(enabled) - set(TASKS) or flow["Name"] != "TriDaily"):
            raise ValueError("请检查 BetterGI 的 TriDaily 任务和结束操作，已阻止运行")
    elif job == HSR:
        cfg = read(MARCH)
        if Path(cfg["game_path"]) != job.game or cfg.get("cloud_game_enable"):
            raise ValueError("请检查三月七本地游戏路径")
        if any(cfg.get(k, False) for k in M_SAFE_OFF):
            raise ValueError("请关闭三月七的体力补充、道具兑换及遗器清理")
    elif job == ZZZ:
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


if __name__ == "__main__":
    initialize()
    for job in JOBS:
        validate(job)
        print(job.name, job.game, job.exe, job.args)
