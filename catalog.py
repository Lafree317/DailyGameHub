"""Static assistant metadata. Keep machine paths and user choices in clients.py."""
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True, kw_only=True)
class GameSpec:
    name: str
    english: str
    folder: str
    binary: str
    assistant: str
    args: tuple[str, ...]
    required: tuple[str, ...]
    icon: str
    description: str
    description_en: str
    settings_exe: str = ""
    settings_args: tuple[str, ...] = ()
    regions: tuple[str, ...] = ("cn", "global")
    global_binary: str = ""
    launcher: Literal["none", "optional", "required"] = "none"
    extra_processes: tuple[str, ...] = ()
    timeout_seconds: int = 3600


# Keys identify client profiles and release packages. Names persist in legacy orders/schedules.
GAMES = {
    "GI": GameSpec(
        name='原神',
        english='Genshin Impact',
        folder='BGI/BetterGI',
        binary='YuanShen.exe',
        assistant='BetterGI.exe',
        args=('startOneDragon', 'TriDaily'),
        required=('Assets', 'DirectML.dll'),
        icon='miHoYo/HYP/1_1/ico/hk4e_cn.ico',
        description='BetterGI   ·   浓缩树脂、历练点、派遣与纪行',
        description_en='BetterGI   ·   Resin, commissions, expeditions and BP',
        global_binary='GenshinImpact.exe',
    ),
    "HSR": GameSpec(
        name='崩坏：星穹铁道',
        english='Honkai: Star Rail',
        folder='March/March7thAssistant_full',
        binary='StarRail.exe',
        assistant='m7a.exe',
        args=('routine', '--non-interactive', '--after-finish', 'Exit'),
        required=('March7th Assistant.exe', 'assets/config/config.example.yaml'),
        icon='miHoYo/HYP/1_1/ico/hkrpg_cn.ico',
        description='三月七助手   ·   回忆之蕾、每日实训与委托',
        description_en='March 7th   ·   Bud of Memories, training and assignments',
        settings_exe='March7th Launcher.exe',
        launcher='optional',
        extra_processes=('march7th assistant.exe',),
    ),
    "ZZZ": GameSpec(
        name='绝区零',
        english='Zenless Zone Zero',
        folder='ZZZ',
        binary='ZenlessZoneZero.exe',
        assistant='OneDragon-RuntimeLauncher.exe',
        args=('--onedragon', '--instance', '1', '--close-game'),
        required=('.runtime', 'src'),
        icon='Cognosphere/HYP/1_0/ico/nap_global.ico',
        description='一条龙   ·   签到、营业、咖啡、调查专项与活跃奖励',
        description_en='OneDragon   ·   Check-in, shop, coffee and combat',
        regions=('cn', 'asia', 'us', 'eu', 'twhkmo'),
        extra_processes=('onedragon-launcher.exe',),
    ),
    "AK": GameSpec(
        name='明日方舟',
        english='Arknights',
        folder='MAA',
        binary='Arknights.exe',
        assistant='MAA.exe',
        args=(),
        required=('MaaCore.dll', 'resource/config.json'),
        icon='arknights.ico',
        description='MAA   ·   执行当前配置，完成后退出',
        description_en='MAA   ·   Current profile and automatic exit',
        settings_args=('--skip-startup-auto-run',),
    ),
    "END": GameSpec(
        name='明日方舟：终末地',
        english='Arknights: Endfield',
        folder='MaaEnd',
        binary='Endfield.exe',
        assistant='MaaEnd.exe',
        args=('--autostart', '--instance', 'EndfieldDaily', '--quit-after-run'),
        required=('agent/go-service.exe', 'agent/cpp-algo.exe', 'interface.json'),
        icon='endfield.ico',
        description='MaaEnd   ·   干员经验五级、帝江号、好友与领奖',
        description_en='MaaEnd   ·   Operator EXP V, Dijiang, friends and rewards',
        launcher='required',
    ),
}
