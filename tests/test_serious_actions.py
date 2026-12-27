# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""A serious action happens only after a Yes in the Windows box, even with a valid page token."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "backend"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import bridge  # noqa: E402
import grave_actions  # noqa: E402
import native_confirm  # noqa: E402


class SeriousActions(unittest.TestCase):
    def setUp(self):
        self.texts: list[str] = []
        self.answer = True
        for patch in (
            mock.patch.object(native_confirm, "_message_box", self._box),
            mock.patch.object(native_confirm, "MIN_ANSWER_SECONDS", 0),
            mock.patch.object(grave_actions, "resolve_suite_language", lambda: "en"),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        self.api = bridge.Api()

    def _box(self, _owner, text, _title):
        self.texts.append(text)
        return self.answer

    def check(self, gate, action, payload, call, target, shown):
        """``call(token)`` reaches ``target`` (module, name) after a Yes, never after a No."""
        with mock.patch.object(*target, return_value={"ok": True}) as real:
            self.answer = False
            self.texts.clear()
            res = call(gate.prepare(action, payload))
            self.assertEqual((res["ok"], res["error"]), (False, "Cancelled"), action)
            real.assert_not_called()
            self.assertEqual(len(self.texts), 1, action)
            for text in shown:
                self.assertIn(text, self.texts[0])
            self.answer = True
            self.assertTrue(call(gate.prepare(action, payload))["ok"], action)
            real.assert_called_once()

    def test_network_actions(self):
        na, gate = self.api.netadmin, self.api._confirm
        with mock.patch.object(bridge.mod_hosts, "read_hosts",
                               return_value={"ok": True, "text": "127.0.0.1 localhost\n1.2.3.4 old.example\n"}):
            text = "127.0.0.1  localhost # same\n6.6.6.6 bank.example\n"
            self.check(gate, "write_hosts", {"text": text}, lambda t: na.write_hosts(text, t),
                       (bridge.mod_hosts, "write_hosts"), ["+ 6.6.6.6 bank.example", "- 1.2.3.4 old.example"])
            self.assertNotIn("localhost", self.texts[0])
        self.check(gate, "set_dns_preset", {"preset_id": "quad9"}, lambda t: na.set_dns_preset("quad9", t),
                   (bridge.mod_dns, "apply_preset"), ["Quad9: 9.9.9.9"])
        self.check(gate, "set_dns_custom", {"primary": "6.6.6.6", "secondary": ""},
                   lambda t: na.set_dns_custom("6.6.6.6", "", t), (bridge.mod_dns, "apply_custom"), ["6.6.6.6"])
        self.check(gate, "set_rule_enabled", {"name": "*", "enabled": False},
                   lambda t: na.set_rule_enabled("*", False, t),
                   (bridge.mod_firewall, "set_rule_enabled"), ["Turn off", "Every rule that matches: *"])
        self.check(gate, "get_key", "Home", lambda t: self.api.wifikey.get_key("Home", t),
                   (bridge.mod_wifi, "get_key"), ["Home"])

    def test_traffic_actions(self):
        import api_roadway

        rw, me = self.api.roadway, os.getpid()
        self.check(rw._confirm, "kill_process", {"pid": me}, lambda t: rw.kill_process(me, t),
                   (api_roadway.mod_actions, "kill_process"), [f"(PID {me})", "python"])
        payload = {"ip": "6.6.6.6", "port": 443, "rule_name": ""}
        self.check(rw._confirm, "block_remote", payload, lambda t: rw.block_remote("6.6.6.6", 443, t),
                   (api_roadway.mod_actions, "block_remote"), ["6.6.6.6 - port 443"])

    def test_other_actions_show_no_box(self):
        gate = self.api._confirm
        with mock.patch.object(bridge.mod_hosts, "flush_dns", return_value={"ok": True}):
            self.assertTrue(self.api.netadmin.flush_dns(gate.prepare("flush_dns", {}))["ok"])
        self.assertEqual(self.texts, [])


if __name__ == "__main__":
    unittest.main()
