"""只测试本机配置、模拟进程与界面，不启动游戏或助手任务。"""
import os
from pathlib import Path
import sys
import tempfile
import threading
import tkinter as tk
import unittest
from unittest.mock import patch
import endfield

import daily
import profiles as p
import runner as r


class QueueTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("daily.prefs.load", return_value=dict(daily.prefs.DEFAULT)))
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.patch("daily.ORDER", self.root / "order.json")
        self.stop = threading.Event()
        self.events = []
        self.patch("runner.validate",lambda job:None)
        self.patch("daily.validate",lambda job:None)
        self.patch("installer.missing",lambda job:False)
        self.patch("runner.LOG", self.root)
        self.patch("runner.processes", lambda: set())


    def patch(self, key, value):
        obj = patch(key, value)
        obj.start()
        self.addCleanup(obj.stop)

    def queue(self):
        return r.run_queue(p.JOBS, self.stop, lambda *args: self.events.append(args), lambda s: None)

    def test_queue_order_real_dummy_processes(self):
        real = r.subprocess.Popen
        commands = []
        def launch(cmd, **kwargs):
            commands.append(cmd)
            kwargs["cwd"]=self.root
            return real([sys.executable, "-c", "pass"], **kwargs)
        self.patch("runner.subprocess.Popen", launch)
        self.patch("runner.bgi_result", lambda _: "未见结束记录")
        self.patch("runner.zzz_result", lambda _: "未见新记录")
        self.assertIn("核对", self.queue())
        self.assertEqual(commands[:3], [[j.exe, *j.args] for j in p.JOBS[:3]])
        self.assertEqual(commands[3], [p.AK.gui])
        self.assertEqual(commands[4], [p.END.exe, "--autostart", "--instance", "EndfieldDaily", "--quit-after-run"])
        self.assertNotIn("流程结束", [item[1] for item in self.events])

    def test_existing_game_blocks(self):
        self.patch("runner.occupied", lambda: ["yuanshen.exe"])
        self.patch("runner.wait_free", lambda _: ["yuanshen.exe"])
        with patch("runner.subprocess.Popen") as launch:
            self.assertIn("退出", self.queue())
            launch.assert_not_called()

    def test_endfield_active_blocks(self):
        self.patch("runner.processes", lambda: {"endfield.exe", "explorer.exe"})
        self.assertEqual(r.occupied(), ["endfield.exe"])

    def test_stop(self):
        real = r.subprocess.Popen
        def launch(cmd, **kwargs):
            kwargs["cwd"]=self.root
            process = real([sys.executable, "-c", "import time;time.sleep(30)"], **kwargs)
            self.stop.set()
            return process
        self.patch("runner.subprocess.Popen", launch)
        self.assertIn("已停止", self.queue())
        self.assertEqual(self.events[-1], (p.GI, "已停止"))

    def test_bgi_previous_log(self):
        self.patch("runner.B", self.root)
        logfile = self.root / "log/better-genshin-impact20260101.log"
        logfile.parent.mkdir()
        logfile.write_text("一条龙和配置组任务结束\n", encoding="utf8")
        old = r.bgi_logs()
        self.assertIn("未见", r.bgi_result(old))
        with logfile.open("a", encoding="utf8") as out:
            out.write("[ERR]\n一条龙和配置组任务结束\n")
        self.assertIn("核对", r.bgi_result(old))

    def test_zzz_record(self):
        self.patch("runner.ACCOUNT", self.root / "game.yml")
        self.patch("runner.GROUP", self.root)
        p.create(self.root / "_group.yml", {"app_list": [{"enabled": True, "app_id": "coffee"}]})
        now = r.time.time()
        self.assertIn("核对", r.zzz_result(now))
        p.create(self.root / "app_run_record/coffee.yml", {"run_status": 1, "run_time_float": now})
        self.assertEqual(r.zzz_result(now), "流程结束")
        self.assertIn("未见", r.zzz_result(now + 1))

    def test_protection(self):
        self.enterContext(patch.object(Path,"is_file",return_value=True))
        cfg = {"game_path":str(p.HSR.game)}
        cfg["use_fuel"] = True
        self.patch("profiles.MARCH", self.root / "config.yaml")
        p.create(p.MARCH, cfg)
        with self.assertRaisesRegex(ValueError, "体力补充"):
            p.validate(p.HSR)

    def make_panel(self):
        win = tk.Tk()
        win.withdraw()
        self.addCleanup(win.destroy)
        self.patch("daily.occupied", lambda: [])
        self.patch("daily.march_ready", lambda: True)
        self.patch("daily.validate", lambda j: None)
        self.calls = []
        self.patch("daily.run_queue", lambda jobs, *_: self.calls.append(jobs) or "结束")
        panel = daily.Panel(win)
        panel.arm()
        self.assertIsNotNone(panel.timer)
        return panel

    def check_run(self, panel, expected):
        self.assertIsNone(panel.timer)
        panel.go.invoke()
        self.assertEqual(panel.events.get(timeout=2)[0], "end")
        self.assertEqual(self.calls, [expected])
        self.assertTrue(all(str(b["state"]) == "disabled" for b in panel.controls))
        panel.move(expected[0], 2)
        self.assertEqual(panel.jobs(), expected)

    def test_resume(self):
        panel = self.make_panel()
        panel.toggles[p.GI].invoke()
        panel.toggles[p.HSR].invoke()
        self.check_run(panel, [p.ZZZ, p.AK, p.END])

    def test_single_toggle(self):
        panel = self.make_panel()
        panel.all_btn.invoke()
        panel.go.invoke()
        self.assertFalse(panel.busy)
        panel.toggles[p.AK].invoke()
        self.check_run(panel, [p.AK])

    def test_ark_settings_launch_native(self):
        panel = self.make_panel()
        settings = next(w for w in panel.rows[p.AK].winfo_children()
                        if isinstance(w, tk.Button) and w["text"] == "设置")
        with patch("daily.subprocess.Popen") as launch:
            settings.invoke()
            self.assertIsNone(panel.timer)
            self.assertEqual(launch.call_args.args[0], [p.AK.gui, "--skip-startup-auto-run"])
            self.assertEqual(launch.call_args.kwargs["cwd"], p.A)

    def test_drag(self):
        panel = self.make_panel()
        panel.begin_drag(p.END)
        self.assertIsNone(panel.timer)
        panel.drag(panel.rows[p.GI].winfo_rooty()+1)
        panel.end_drag()
        panel.toggles[p.HSR].invoke()
        self.assertEqual(daily.load_order(), [p.END, p.GI, p.HSR, p.ZZZ, p.AK])
        self.check_run(panel, [p.END, p.GI, p.ZZZ, p.AK])

    def test_all_toggle(self):
        panel = self.make_panel()
        panel.all_btn.invoke()
        panel.all_btn.invoke()
        self.check_run(panel, list(p.JOBS))

    def test_order_corrupt(self):
        daily.ORDER.write_text('["bad"]')
        self.assertEqual(daily.load_order(), list(p.JOBS))

    def test_endfield_config(self):
        cfg = endfield.config()
        endfield.validate_config(cfg)
        tasks = {t["taskName"]: t["optionValues"] for t in cfg["instances"][0]["tasks"]}
        fight = tasks["ProtocolSpace"]
        self.assertEqual(fight["OperatorProgression"]["caseName"], "OperatorEXP")
        self.assertEqual(fight["ProtocolSpaceLevel"]["caseName"], "ProtocolSpaceLevel05")
        self.assertFalse(tasks["DailyRewards"]["DailyTaskLevelUpOperator"]["value"])
        fight["ProtocolSpaceUseSpMedication"]["caseName"] = "UseMedication"
        with self.assertRaises(ValueError):
            endfield.validate_config(cfg)

    def test_endfield_result(self):
        now = r.datetime.now().astimezone()
        p.create(self.root / "history/EndfieldDaily.json", [
            dict(startedAt=now.isoformat(), result="succeeded", tasks=[{"status":"succeeded"}])])
        self.assertEqual(endfield.result(self.root, now.timestamp()), "流程结束")
        self.assertEqual(endfield.result(self.root, now.timestamp()+10), "未见新记录")

    def test_offscreen_panel(self):
        win = tk.Tk()
        win.withdraw()
        self.addCleanup(win.destroy)
        panel = daily.Panel(win)
        self.assertEqual(panel.jobs(), list(p.JOBS))
        self.patch("daily.occupied", lambda: [])
        self.patch("daily.march_ready", lambda: False)
        self.assertFalse(panel.preflight())
        self.assertIn("首次", panel.status["text"])
        self.patch("daily.march_ready", lambda: True)
        panel.arm()
        self.assertIsNotNone(panel.timer)
        panel.stop()
        self.assertIsNone(panel.timer)
        panel.selected[p.ZZZ].set(False)
        panel.changed()
        self.assertEqual(panel.jobs(), [p.GI, p.HSR, p.AK, p.END])


if __name__ == "__main__":
    unittest.main()
