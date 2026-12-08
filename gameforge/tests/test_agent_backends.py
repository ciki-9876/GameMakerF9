"""Studio craftsman backends: settings file, OpenCode event mapping, usage log, stop.

  ~/PixelWorkbench/.venv/bin/python -m unittest discover -s gameforge/tests -v

Uses a fake `opencode` script, so it needs no network, no key and no model.
"""
import json
import os
import stat
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1] / "studio"
sys.path.insert(0, str(STUDIO))

import agent_backends as AB  # noqa: E402

FAKE = r"""#!/usr/bin/env python3
import json, sys, time, os
args = sys.argv[1:]
open(os.environ["FAKE_ARGS"], "w").write(json.dumps({"args": args, "cfg": os.environ.get("OPENCODE_CONFIG_CONTENT"),
                                                     "key": os.environ.get("OPENAI_API_KEY")}))
sid = "ses_fake1"
def ev(t, part): print(json.dumps({"type": t, "sessionID": sid, "part": part}), flush=True)
if "SLOW" in args[-1]:
    ev("step_start", {}); time.sleep(30)
ev("step_start", {})
ev("tool_use", {"tool": "gameforge_design_lint", "state": {"status": "completed", "input": {"project": "x"}, "output": "{\"passed\": true}"}})
ev("tool_use", {"tool": "edit", "state": {"status": "completed", "input": {"filePath": "/w/design/a.md"}, "output": "ok"}})
ev("step_finish", {"tokens": {"input": 100, "output": 20, "reasoning": 5, "cache": {"read": 50, "write": 0}}, "cost": 0.002})
ev("text", {"text": "改好了"})
ev("step_finish", {"tokens": {"input": 10, "output": 5, "reasoning": 0, "cache": {"read": 0, "write": 0}}, "cost": 0.001})
"""


class Backends(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        AB.CONF_DIR, AB.CONF, AB.USAGE, AB.RUNTIME = cls.tmp / "conf", cls.tmp / "conf" / "studio.json", cls.tmp / "usage.jsonl", cls.tmp / "rt"
        fake = cls.tmp / "opencode"
        fake.write_text(FAKE)
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        AB.opencode_exe = lambda: str(fake)
        os.environ["FAKE_ARGS"] = str(cls.tmp / "args.json")
        import server
        cls.server = server
        server.save_state = lambda: None            # never touch the real studio_state.json
        server.S = {"xp": 0, "badges": [], "sessions": {}, "oc_sessions": {}}
        cls.events = []
        server.emit = lambda job, typ, **d: cls.events.append({"job": job, "type": typ, **d})

    def setUp(self):
        self.events.clear()

    def test_settings_masked_and_private(self):
        AB.update({"backend": "opencode", "model": "openai/gpt-x", "keys": {"openai": "sk-test-1234567890abcd"}})
        self.assertEqual(stat.S_IMODE(AB.CONF.stat().st_mode), 0o600)
        pub = AB.public()
        self.assertEqual(pub["keys"]["openai"], "••••abcd")
        self.assertNotIn("sk-test", json.dumps(pub))
        AB.update({"keys": {"openai": "••••abcd"}})            # a masked value sent back must not overwrite the key
        self.assertEqual(AB.load()["keys"]["openai"], "sk-test-1234567890abcd")
        self.assertEqual(AB.missing_key("openai/gpt-x"), "")
        self.assertIn("Key", AB.missing_key("anthropic/claude-x"))
        self.assertEqual(AB.missing_key("opencode/some-free"), "")
        AB.update({"clear_keys": ["openai"], "backend": "claude"})
        self.assertNotIn("openai", AB.load()["keys"])

    def test_opencode_events_usage_and_session(self):
        AB.update({"keys": {"openai": "sk-test-1234567890abcd"}})
        ok = self.server.run_opencode("agent-1", "proj", "改一下", "系统提示", "openai/gpt-x", resume="ses_old")
        self.assertTrue(ok)
        types = [e["type"] for e in self.events]
        self.assertEqual(types[0], "agent_start")
        self.assertEqual(types[-1], "agent_done")
        tools = [e for e in self.events if e["type"] == "agent_tool"]
        self.assertEqual([t["name"] for t in tools], ["design_lint", "Edit"])
        self.assertEqual(sum(1 for e in self.events if e["type"] == "agent_result" and e["ok"]), 2)
        done = self.events[-1]
        self.assertEqual(done["turns"], 2)
        self.assertEqual(done["tokens"]["input"], 160)
        self.assertEqual(done["tokens"]["output"], 25)
        self.assertAlmostEqual(done["cost"], 0.003)
        self.assertEqual(done["text"], "改好了")
        self.assertEqual(self.server.S["oc_sessions"]["proj"], "ses_fake1")
        a = json.loads(Path(os.environ["FAKE_ARGS"]).read_text())
        self.assertEqual(a["args"][:5], ["run", "--format", "json", "-m", "openai/gpt-x"])
        self.assertIn("-s", a["args"])
        self.assertEqual(a["key"], "sk-test-1234567890abcd")
        self.assertIn("instructions", json.loads(a["cfg"]))
        u = AB.usage("proj")
        self.assertEqual(u["last"]["backend"], "opencode")
        self.assertEqual(u["project"]["output"], 25)

    def test_stop(self):
        t = threading.Thread(target=self.server.run_opencode, args=("agent-2", "proj", "SLOW", "s", "opencode/x-free"))
        t.start()
        for _ in range(100):
            if self.server.CURRENT.get("proc"):
                break
            time.sleep(0.05)
        time.sleep(0.3)
        self.assertTrue(self.server.stop_agent())
        t.join(10)
        self.assertFalse(t.is_alive())
        done = self.events[-1]
        self.assertEqual(done["type"], "agent_done")
        self.assertTrue(done["stopped"])


if __name__ == "__main__":
    unittest.main()
