"""离线安装回归测试，仅在临时目录解压模拟文件。"""
from dataclasses import replace
import hashlib
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile
import tkinter as tk
import daily
import installer as i
import profiles as p


class Installation(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(daily.clients.CONFIG["AK"],game="test.exe"))
        self.enterContext(patch("daily.prefs.load", return_value=dict(daily.prefs.DEFAULT)))
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cancel = threading.Event()
        self.home = self.root / "new helper"
        self.job = replace(p.AK, exe=self.home/"MAA.exe", gui=self.home/"MAA.exe")
        self.file = self.root/"fixture.zip"
        self.patch(patch.object(i, "CACHE", self.root))
        self.patch(patch.dict(i.REQUIRED, {self.job: i.REQUIRED[p.AK]}))
        self.fixture()

    def patch(self, obj):
        self.addCleanup(obj.stop)
        return obj.start()

    def fixture(self, broken=False):
        with zipfile.ZipFile(self.file, "w") as z:
            for name in ("MAA.exe", *i.REQUIRED[p.AK], "config/gui.json"):
                if broken and name=="MaaCore.dll":
                    continue
                z.writestr("folder/"+name, b"test")
        self.item = dict(url="https://github.com/fixture.zip",size=self.file.stat().st_size,
                         sha256=hashlib.sha256(self.file.read_bytes()).hexdigest())
        self.patch(patch.dict(i.PACKAGES, {self.job:self.item}))

    def install(self):
        i.install(self.job, self.cancel, lambda _:None)

    def test_fresh(self):
        self.install()
        self.assertFalse(i.missing(self.job))
        self.assertFalse(self.file.exists())
        with patch("installer.fetch",side_effect=AssertionError):
            self.install()

    def test_repair_preserves_settings(self):
        path=self.home/"config/gui.json"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"my config")
        self.job.gui.write_bytes(b"existing")
        self.install()
        self.assertEqual(path.read_bytes(),b"my config")
        self.assertEqual(self.job.gui.read_bytes(),b"existing")
        self.assertFalse(i.missing(self.job))

    def test_wrong_digest(self):
        self.item["sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"校验失败"):
            self.install()
        self.assertFalse(self.file.exists())
        self.assertFalse(self.home.exists())

    def test_invalid_layout(self):
        self.fixture(True)
        with self.assertRaisesRegex(ValueError,"目录结构"):
            self.install()
        self.assertFalse(self.home.exists())

    def test_resume(self):
        data=self.file.read_bytes()
        self.file.write_bytes(data[:30])
        def resume(args,cancel,progress):
            self.assertIn("-C",args)
            self.assertEqual(self.file.read_bytes(),data[:30])
            with self.file.open("ab") as f:
                f.write(data[30:])
            progress()
            return 0
        with patch("installer.run",resume):
            self.assertEqual(i.fetch(self.item,self.cancel,lambda _:None),self.file)

    def test_cancel(self):
        self.cancel.set()
        with self.assertRaises(i.Cancelled):
            self.install()
        self.assertTrue(self.file.exists())
        self.assertFalse(self.home.exists())

    def panel(self):
        self.patch(patch("daily.occupied",return_value=[]))
        self.patch(patch("daily.ORDER",self.root/"order.json"))
        win=tk.Tk()
        win.withdraw()
        self.addCleanup(win.destroy)
        return daily.Panel(win)

    def test_settings_installs_before_open(self):
        panel=self.panel()
        with patch("installer.install") as install, patch("daily.subprocess.Popen") as launch, \
             patch("installer.missing", side_effect=lambda job: job == p.AK and not install.called):
            panel.open_helper(p.AK)
            self.assertTrue(panel.busy)
            event=panel.events.get(timeout=3)
            panel.events.put(event)
            panel.poll()
            install.assert_called_once()
            launch.assert_called_once()
            self.assertFalse(panel.busy)

    def test_preflight_no_download(self):
        panel=self.panel()
        with patch("installer.missing",return_value=True),patch("installer.install") as install:
            self.assertFalse(panel.preflight([p.AK]))
            self.assertEqual(panel.states[p.AK]["text"],"待安装")
            install.assert_not_called()

    def test_failure_no_launch(self):
        panel=self.panel()
        with patch("installer.missing",return_value=True), \
             patch("installer.install",side_effect=ValueError("校验失败")), \
             patch("daily.messagebox.showerror") as error, patch("daily.subprocess.Popen") as launch:
            panel.open_helper(p.AK)
            event=panel.events.get(timeout=3)
            panel.events.put(event)
            panel.poll()
            error.assert_called_once()
            launch.assert_not_called()
            self.assertFalse(panel.busy)
            self.assertEqual(panel.go["state"],"normal")
