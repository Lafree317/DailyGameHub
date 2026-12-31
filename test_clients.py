import tempfile
from datetime import datetime, timezone
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch
import clients
import daily
import endfield
from runner import reset_at
from test_preferences import widgets


class ClientTests(unittest.TestCase):
    def test_settings_roundtrip(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(clients,"FILE",Path(temp)/"clients.json"):
            cfg = clients.load()
            self.assertTrue(all(not v["game"] for v in cfg.values()))
            cfg["ZZZ"]["region"] = "asia"
            cfg["GI"].update(region="global",game=str(Path(temp)/"GenshinImpact.exe"))
            clients.save(cfg)
            self.assertEqual(clients.load(),cfg)
            cfg["GI"]["region"] = "cn"
            with self.assertRaises(ValueError):
                clients.save(cfg)
            self.assertEqual(clients.load()["GI"]["region"],"global")

    def test_bad_paths_and_regions(self):
        cfg=clients.defaults()
        cfg["ZZZ"]["region"]="global"
        with self.assertRaises(ValueError):
            clients.validate(cfg)
        cfg["ZZZ"]["region"]="eu"
        cfg["HSR"]["helper"]=cfg["GI"]["helper"]
        with self.assertRaises(ValueError):
            clients.validate(cfg)

    def test_reset(self):
        now = datetime(2026,5,5,5,tzinfo=timezone.utc)
        for region,expected in [("cn",(4,20)),("asia",(4,20)),("twhkmo",(4,20)),("us",(4,9)),("eu",(5,3))]:
            result = reset_at(now,region).astimezone(timezone.utc)
            self.assertEqual((result.day,result.hour),expected)

    def test_endfield_global(self):
        with patch.object(endfield,"REGION","Global"):
            cfg=endfield.config()
            endfield.validate_config(cfg)
            opts=cfg["instances"][0]["tasks"][0]["optionValues"]
            self.assertEqual(opts["LaunchGamePCRegion"]["caseName"],"Global")
            opts["LaunchGamePCRegion"]["caseName"]="CN"
            with self.assertRaises(ValueError):
                endfield.validate_config(cfg)

    def test_dialog(self):
        w=tk.Tk()
        w.withdraw()
        self.addCleanup(lambda: w.destroy() if not panel.restart else None)
        with patch("daily.prefs.load",return_value=dict(daily.prefs.DEFAULT)),patch.object(clients,"CONFIG",clients.defaults()):
            panel=daily.Panel(w)
            panel.clients.invoke()
            items=list(widgets(panel.dialog))
            games,regions=[c for c in items if isinstance(c,ttk.Combobox)]
            games.current(clients.KEYS.index("ZZZ"))
            games.event_generate("<<ComboboxSelected>>")
            w.update_idletasks()
            self.assertEqual(len(regions["values"]),5)
            regions.current(2)
            with patch.object(clients,"save") as save:
                next(c for c in items if isinstance(c,tk.Button) and c["text"]=="保存并重启面板").invoke()
                self.assertEqual(save.call_args.args[0]["ZZZ"]["region"],"us")
                self.assertTrue(panel.restart)
