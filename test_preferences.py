"""面板和调度测试。禁用真实游戏、任务注册及用户文件写入。"""
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch
import daily
import preferences as prefs
import locale_ui as ui


def widgets(w):
    for c in w.winfo_children():
        yield c
        yield from widgets(c)


class PreferenceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.enterContext(patch.object(prefs,"FILE",root/"prefs.json"))
        self.enterContext(patch.object(daily,"ORDER",root/"order.json"))
        self.sync = self.enterContext(patch.object(prefs,"sync"))
        self.enterContext(patch("daily.occupied",return_value=[]))
        self.enterContext(patch("daily.march_ready",return_value=True))
        self.enterContext(patch("daily.validate"))
        self.enterContext(patch("installer.missing",return_value=False))
        self.desktop = self.enterContext(patch.object(prefs,"unlocked",return_value=True))
        self.run_queue = self.enterContext(patch("daily.run_queue",return_value="流程结束"))
        self.addCleanup(setattr,ui,"language","zh")

    def panel(self):
        w=tk.Tk()
        w.withdraw()
        self.addCleanup(w.destroy)
        return daily.Panel(w)

    def test_default_off(self):
        self.assertFalse(prefs.load()["daily"])
        self.assertFalse(prefs.load()["startup"])
        prefs.save(dict(prefs.DEFAULT,language="en"))
        self.sync.assert_not_called()
        self.assertEqual(prefs.load()["language"],"en")

    def test_bad_time_or_selection(self):
        for bad in ("24:00","8:03","12:60","12:99",""):
            with self.assertRaises(ValueError):
                prefs.save(dict(prefs.DEFAULT,time=bad,daily=True))
        with self.assertRaises(ValueError):
            prefs.save(dict(prefs.DEFAULT,games=[],daily=True))
        self.sync.assert_not_called()

    def test_failure_preserves_saved_settings(self):
        prefs.save(dict(prefs.DEFAULT,language="en"))
        self.sync.side_effect=OSError("denied")
        with self.assertRaises(OSError):
            prefs.save(dict(prefs.DEFAULT,startup=True))
        self.assertEqual(prefs.load()["language"],"en")
        self.assertFalse(prefs.load()["startup"])

    def test_settings_ui(self):
        p=self.panel()
        p.arm()
        p.options.invoke()
        self.assertIsNone(p.timer)
        controls=list(widgets(p.dialog))
        next(c for c in controls if isinstance(c,tk.Radiobutton) and c["text"]=="English").invoke()
        for c in controls:
            if isinstance(c,tk.Checkbutton) and not c["text"]:
                c.invoke()
        next(c for c in controls if isinstance(c,tk.Button) and c["text"]=="保存").invoke()
        self.assertEqual(p.go["text"],"Start")
        self.assertEqual(p.badge["text"],"Daily 08:00")
        self.assertTrue(prefs.load()["startup"])
        self.assertTrue(prefs.load()["daily"])
        self.sync.assert_called_once()
        p.options.invoke()
        controls=list(widgets(p.dialog))
        next(c for c in controls if isinstance(c,tk.Radiobutton) and c["text"]=="简体中文").invoke()
        next(c for c in controls if isinstance(c,tk.Button) and c["text"]=="Save").invoke()
        self.assertEqual(p.go["text"],"开始日常")

    def test_schedule(self):
        p=self.panel()
        a,b=p.order[:2]
        p.move(b,0)
        p.toggles[b].invoke()
        p.prefs.update(daily=True,games=[a.name,b.name])
        p.scheduled()
        self.assertEqual(p.planned,[b,a])
        p.win.after_cancel(p.timer)
        p.countdown(0)
        self.assertEqual(p.events.get(timeout=2)[0],"end")
        self.assertEqual(self.run_queue.call_args.args[0],[b,a])
        self.assertNotIn(b,p.jobs())

    def test_cancel_and_busy(self):
        p=self.panel()
        p.prefs.update(daily=True)
        p.scheduled()
        p.stop()
        self.assertIsNone(p.timer)
        self.assertIsNone(p.planned)
        p.busy=True
        p.scheduled()
        self.assertIsNone(p.timer)
        self.run_queue.assert_not_called()

    def test_lock(self):
        p=self.panel()
        p.prefs.update(daily=True)
        self.desktop.return_value=False
        p.scheduled()
        self.assertIsNone(p.timer)
        self.desktop.return_value=True
        p.scheduled()
        p.win.after_cancel(p.timer)
        self.desktop.return_value=False
        p.countdown(0)
        self.assertIsNone(p.planned)
        self.run_queue.assert_not_called()
