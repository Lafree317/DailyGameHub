"""Freeze the behavior users rely on before changing the integration layer."""
import unittest
import endfield
from unittest.mock import patch
from pathlib import Path
import tempfile
import json

import daily
import profiles as p
import runner
import installer
import locale_ui


class Compatibility(unittest.TestCase):
    def test_existing_commands(self):
        expected = {
            "原神": ("BetterGI.exe", ("startOneDragon","TriDaily"), "BetterGI.exe", ()),
            "崩坏：星穹铁道": ("m7a.exe", ("routine","--non-interactive","--after-finish","Exit"), "March7th Launcher.exe", ()),
            "绝区零": ("OneDragon-RuntimeLauncher.exe", ("--onedragon","--instance","1","--close-game"), "OneDragon-RuntimeLauncher.exe", ()),
            "明日方舟": ("MAA.exe", (), "MAA.exe", ("--skip-startup-auto-run",)),
            "明日方舟：终末地": ("MaaEnd.exe", ("--autostart","--instance","EndfieldDaily","--quit-after-run"), "MaaEnd.exe", ()),
        }
        by_name = {job.name:job for job in p.JOBS}
        for name, (exe, args, gui, gui_args) in expected.items():
            with self.subTest(name=name):
                job = by_name[name]
                self.assertEqual(runner.command(job), [job.gui.parent / exe, *args])
                self.assertEqual((job.gui.name,job.gui_args),(gui,gui_args))
                self.assertIn(job,installer.PACKAGES)
                self.assertIn(job,installer.REQUIRED)
                self.assertIn(job.name,locale_ui.EN)
                self.assertIn(job.description,locale_ui.EN)

    def test_reversed_order_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(daily,"ORDER",Path(tmp)/"order.json"):
            jobs = list(reversed(p.JOBS))
            daily.ORDER.write_text(json.dumps([j.name for j in jobs]),encoding="utf8")
            self.assertEqual(daily.load_order(),jobs)

    def test_maa_read_only(self):
        with patch("profiles.create") as create, patch.object(Path,"is_file",return_value=True):
            p.initialize(p.AK)
            create.assert_not_called()

    def test_leftover_process_pauses_queue(self):
        import threading
        with tempfile.TemporaryDirectory() as tmp, patch.object(runner,"LOG",Path(tmp)), \
             patch("runner.run_one",return_value="流程结束") as run, \
             patch("runner.wait_free",return_value=["leftover.exe"]):
            result=runner.run_queue(p.JOBS,threading.Event(),lambda *_:None,lambda _:None)
            self.assertIn("退出",result)
            self.assertEqual(run.call_count,1)

    def test_registry(self):
        import catalog
        import clients
        self.assertEqual(set(catalog.GAMES),set(p.VALIDATORS))
        self.assertEqual(set(p.JOBS),set(installer.PACKAGES))
        self.assertEqual(set(p.JOBS),set(installer.REQUIRED))
        self.assertEqual(len(set(j.name for j in p.JOBS)),len(p.JOBS))
        self.assertEqual(len({spec.folder.lower() for spec in catalog.GAMES.values()}),len(p.JOBS))
        self.assertLessEqual(p.INITIALIZERS.keys(),catalog.GAMES.keys())
        self.assertLessEqual(runner.HOOKS.keys(),catalog.GAMES.keys())
        for job in p.JOBS:
            spec = catalog.GAMES[job.key]
            self.assertGreater(spec.timeout_seconds,0)
            self.assertTrue(spec.regions)
            self.assertLessEqual(set(spec.regions),clients.REGIONS.keys())
            self.assertEqual(job.command(settings=True),[job.gui,*spec.settings_args])
            self.assertEqual(job.command(),[job.exe,*spec.args])
            self.assertEqual(job.gui.parent,job.exe.parent)
            self.assertEqual(locale_ui.EN[job.name],spec.english)
        self.assertIn(endfield.INSTANCE,p.END.args)

    def test_legacy_client_file_and_schedule(self):
        import clients
        import preferences
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(clients,"FILE",Path(tmp)/"clients.json"), \
                patch.object(preferences,"FILE",Path(tmp)/"settings.json"):
            cfg=clients.defaults()
            cfg.pop("END")
            cfg["ZZZ"]["region"]="us"
            raw=json.dumps(cfg)
            clients.FILE.write_text(raw,encoding="utf8")
            loaded=clients.load()
            self.assertEqual(loaded["ZZZ"]["region"],"us")
            self.assertEqual(loaded["END"],clients.defaults()["END"])
            self.assertEqual(clients.FILE.read_text(encoding="utf8"),raw)
            settings=dict(preferences.DEFAULT,daily=True,games=[p.AK.name,p.ZZZ.name])
            preferences.FILE.write_text(json.dumps(settings),encoding="utf8")
            self.assertEqual(preferences.load(),settings)

    def test_append_to_legacy_order(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(daily,"ORDER",Path(tmp)/"order.json"):
            saved=list(reversed(p.JOBS[:-1]))
            daily.ORDER.write_text(json.dumps([j.name for j in saved]),encoding="utf8")
            self.assertEqual(daily.load_order(),saved+[p.JOBS[-1]])
            daily.ORDER.write_text(json.dumps([p.GI.name,p.GI.name]),encoding="utf8")
            self.assertEqual(daily.load_order(),list(p.JOBS))

    def test_results_never_ignore_errors(self):
        for job in p.JOBS:
            run=runner.RunEvidence(job,100,None,True,12)
            self.assertEqual(runner.outcome(run),"退出码 12")
        self.assertEqual(runner.outcome(runner.RunEvidence(p.HSR,100,None,False,3)),"待首次确认")
        self.assertEqual(runner.outcome(runner.RunEvidence(p.AK,100,None,False,0)),"未检测到游戏")
        self.assertEqual(runner.outcome(runner.RunEvidence(p.AK,100,None,True,0)),"流程结束")

    def test_cancel_between_games(self):
        import threading
        cancel=threading.Event()
        def pause(event):
            event.set()
            return ["game.exe"]
        with tempfile.TemporaryDirectory() as tmp, patch.object(runner,"LOG",Path(tmp)), \
                patch("runner.run_one",return_value="流程结束") as run,patch("runner.wait_free",pause):
            result=runner.run_queue(p.JOBS,cancel,lambda *_:None,lambda _:None)
            self.assertIn("已停止队列",result)
            self.assertEqual(run.call_count,1)

    def test_stop_command(self):
        from unittest.mock import Mock
        proc=Mock()
        proc.poll.return_value=0
        with patch("runner.subprocess.run") as control:
            runner.request_stop(p.HSR,proc,runner.HOOKS["HSR"])
            self.assertEqual(control.call_args.args[0],[p.HSR.exe,"--control","current","stop"])
            proc.terminate.assert_not_called()

    def test_bad_package(self):
        valid=installer.PACKAGES[p.AK]
        for fields in (dict(url="https://example.com/MAA.zip"),dict(size=-1),dict(sha256="invalid")):
            with self.assertRaises(ValueError):
                installer.validate_package({**valid,**fields})

    def test_failed_write_restores_tasks(self):
        from unittest.mock import Mock
        import preferences
        folder=Mock()
        def sync(cfg, undo):
            undo.append((folder,"test","previous","sid"))
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(preferences,"FILE",Path(tmp)/"settings.json"), \
                patch("preferences.sync",sync),patch.object(Path,"replace",side_effect=OSError):
            original=json.dumps(preferences.DEFAULT)
            preferences.FILE.write_text(original,encoding="utf8")
            with self.assertRaises(OSError):
                preferences.save(dict(preferences.DEFAULT,startup=True))
            folder.RegisterTask.assert_called_once_with("test","previous",6,"sid",None,3)
            self.assertEqual(preferences.FILE.read_text(encoding="utf8"),original)
            self.assertEqual(list(Path(tmp).glob("*.tmp")),[])
