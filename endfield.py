"""MaaEnd v3.7.1 的独立 MXU 实例与执行记录。"""
import json
from datetime import datetime
from pathlib import Path

from clients import CONFIG, ROOT
LAUNCHER = Path(CONFIG["END"]["launcher"] or ROOT/"unconfigured/Launcher.exe")
REGION = "Global" if CONFIG["END"]["region"]=="global" else "CN"
INSTANCE = "EndfieldDaily"
LAUNCH = "__MXU_PRETASK__LaunchGamePC"
TASKS = (LAUNCH, "VisitFriends", "DijiangRewards", "ProtocolSpace", "DailyRewards", "CloseGamePC")


def task(name, enabled=True, **options):
    values = {}
    for key, value in options.items():
        if isinstance(value, bool):
            values[key] = dict(type="switch", value=value)
        elif isinstance(value, dict):
            values[key] = dict(type="input", values=value)
        else:
            values[key] = dict(type="select", caseName=value)
    return dict(id="daily-" + name, taskName=name, enabled=enabled, optionValues=values)


def config(target="OperatorEXP", level=5):
    tasks = [
        task(LAUNCH, LaunchGamePCRegion=REGION, LaunchGamePCLauncherPath="Manual",
             LaunchGamePCLauncherExe={"LauncherExe": str(LAUNCHER)}, LaunchGamePCGameSetting=False),
        task("VisitFriends", VisitFriendsRemark=False, BtwAutoStockpileElasticGoodsEnable=False),
        task("DijiangRewards", FastCollect=True, FastCollectClue=True, FastCollectProduction=True,
             AssistSetting=False, ReceptionRoomStage=False, ManufacturingStage=False,
             GrowthChamberStage=False, ClueOverflowSend=False, AutoStartExchange=False),
        task("ProtocolSpace", enabled=bool(target), AutoFightSetting=True,
             ProtocolSpaceTeamChoose="ProtocolSpaceTeamChooseDefault", ProtocolSpaceMode="ByCount",
             ProtocolSpaceTab="WeaponProgression" if target == "WeaponEXP" else "OperatorProgression",
             OperatorProgression="T-Creds" if target == "T-Creds" else "OperatorEXP",
             WeaponProgression="WeaponEXP", OperatorEXPRewardsSetOption="AdvancedCombatRecord",
             ProtocolSpaceLevel=f"ProtocolSpaceLevel{level:02d}", ProtocolSpaceFailedCount="ProtocolSpaceFailedCount2",
             ProtocolSpaceSuccessCount="ProtocolSpaceSuccessCountUnlimited",
             ProtocolSpaceObtainMode="ObtainScaling1", ProtocolSpaceUseSpMedication="EndTask"),
        task("DailyRewards", DailyEmailRewards=True, DailyTaskRewards=True,
             DailyClaimDeliveryJobsRewards=True, DailyProtocolPassRewards=True,
             DailyEventRewards=True, DailyActivityFullWarning=True, DailyTaskUpgradeWeapon=False,
             DailyTaskAssemble=False, DailyTaskLevelUpOperator=False, DailyTaskCreation=False),
        task("CloseGamePC", CloseGamePCCloseLauncher=False, CloseGamePCApplyGameSetting=False)
    ]
    instance = dict(id=INSTANCE, name=INSTANCE, controllerName="Win32-Front", resourceName="官服",
                    tasks=tasks, schedulePolicies=[], preActions=[])
    return dict(version="1.0", instances=[instance], lastActiveInstanceId=INSTANCE, presetInitialized=True,
                settings=dict(theme="system", language="zh-CN", autoStartInstanceId=INSTANCE,
                              autoRunOnLaunch=False, webServerEnabled=False, helpImproveSoftware=False,
                              minimizeToTray=False, scheduledUpdateCheckEnabled=False))


def validate_config(data):
    matches = [i for i in data["instances"] if i["name"] == INSTANCE]
    if len(matches) != 1 or matches[0]["id"] != INSTANCE:
        raise ValueError("请恢复 MaaEnd 中的 EndfieldDaily 实例名称")
    inst = matches[0]
    if inst["controllerName"] != "Win32-Front" or inst["resourceName"] != "官服":
        raise ValueError("请在 MaaEnd 选择 PC 前台连接")
    active = [t for t in inst["tasks"] if t.get("enabledByController", {}).get("Win32-Front", t["enabled"])]
    names = [t["taskName"] for t in active]
    if len(names) < 3 or names[0] != LAUNCH or names[-1] != "CloseGamePC" or set(names) - set(TASKS):
        raise ValueError("请检查终末地的启动、日常任务和退出顺序")
    for t in active:
        v = t["optionValues"]
        if t["taskName"] == LAUNCH and (
            v.get("LaunchGamePCRegion",{}).get("caseName") != REGION or
            Path(v.get("LaunchGamePCLauncherExe",{}).get("values",{}).get("LauncherExe","")) != LAUNCHER
        ):
            raise ValueError("MaaEnd · 请核对启动器路径及区服")
        if t["taskName"] == "ProtocolSpace" and (
            v.get("ProtocolSpaceUseSpMedication", {}).get("caseName") != "EndTask"
            or v.get("ProtocolSpaceObtainMode", {}).get("caseName") != "ObtainScaling1"
            or v.get("ProtocolSpaceMode", {}).get("caseName") != "ByCount"
        ):
            raise ValueError("请在协议空间选择按次数、单倍领取、理智不足结束任务")
        if t["taskName"] == "DailyRewards" and any(v.get(k, {}).get("value") for k in
                ("DailyTaskUpgradeWeapon", "DailyTaskAssemble", "DailyTaskLevelUpOperator", "DailyTaskCreation")):
            raise ValueError("终末地奖励配置含额外消耗，请关闭自动升级和制作")


def result(folder, started):
    path = folder / "history" / (INSTANCE + ".json")
    if path.is_file():
        records = json.loads(path.read_text(encoding="utf-8-sig"))
        for record in records:
            if datetime.fromisoformat(record["startedAt"]).timestamp() >= started - 1:
                if record.get("result") == "succeeded" and record.get("tasks"):
                    return "流程结束"
                return "有项目待核对"
    return "未见新记录"
