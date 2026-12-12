"""The panel restarts itself after a code update instead of asking the user to restart server.py: it waits until the
code settles, checks the new code starts (server.py --check), waits until nothing runs, then re-execs; broken code keeps
the old process serving and says why. /api/health tells open pages when to reload; POST /api/restart forces it."""
import json
import os
import subprocess
import sys
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge" / "studio"))
import server as S  # noqa: E402


class Reload(unittest.TestCase):
    def setUp(self):
        self.saved = (S.CODE_AT_START, dict(S.RESTART), S.code_ok, S.restart_now, dict(S.CURRENT))
        self.calls = []
        S.restart_now = lambda: self.calls.append("restart") or True
        S.code_ok = lambda: ""
        S.RESTART.update(pending=False, broken="", seen=S.code_mtime(), stable_since=0.0, forced=False)
        S.CURRENT["job"] = None
        S.CURRENT["proc"] = None

    def tearDown(self):
        S.CODE_AT_START = self.saved[0]
        S.RESTART.clear()
        S.RESTART.update(self.saved[1])
        S.code_ok, S.restart_now = self.saved[2], self.saved[3]
        S.CURRENT.clear()
        S.CURRENT.update(self.saved[4])

    def test_no_change_no_restart(self):
        S.CODE_AT_START = S.code_mtime()
        self.assertEqual(S.watch_tick(settle=0), "same")
        self.assertEqual(self.calls, [])
        self.assertFalse(S.health()["restart_pending"])

    def test_changed_code_restarts_when_settled_and_idle(self):
        S.CODE_AT_START = S.code_mtime() - 100                  # as if files changed after start
        S.RESTART["stable_since"] = time.time()
        self.assertEqual(S.watch_tick(settle=60), "settling")    # just edited: wait
        S.RESTART["stable_since"] = 0
        S.CURRENT["job"] = "j1"                                  # a job is running: wait for it
        self.assertEqual(S.watch_tick(settle=0), "busy")
        h = S.health()
        self.assertTrue(h["restart_pending"] and h["busy"] and h["autoreload"])
        S.CURRENT["job"] = None
        self.assertEqual(S.watch_tick(settle=0), "restart")
        self.assertEqual(self.calls, ["restart"])

    def test_broken_code_keeps_old_process(self):
        S.CODE_AT_START = S.code_mtime() - 100
        S.code_ok = lambda: "SyntaxError: invalid syntax"
        self.assertEqual(S.watch_tick(settle=0), "broken")
        self.assertEqual(S.watch_tick(settle=0), "broken")         # not re-checked until the code changes again
        self.assertEqual(self.calls, [])
        self.assertIn("SyntaxError", S.health()["broken"])
        S.RESTART["seen"] -= 10                                    # a new edit clears the verdict
        self.assertEqual(S.watch_tick(settle=0), "changing")
        self.assertEqual(S.health()["broken"], "")

    def test_restart_endpoint_and_check_flag(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), S.H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        try:
            req = urllib.request.Request(base + "/api/restart", data=b"{}", method="POST",
                                         headers={"Content-Type": "application/json"})
            r = json.loads(urllib.request.urlopen(req, timeout=10).read())
            self.assertTrue(r["ok"])
            self.assertTrue(S.RESTART["forced"])
            S.CODE_AT_START = S.code_mtime()
            self.assertEqual(S.watch_tick(settle=0), "restart")      # forced: no code change needed
            hz = json.loads(urllib.request.urlopen(base + "/api/health", timeout=10).read())
            for k in ("started", "pid", "web", "autoreload", "restart_pending", "busy", "broken"):
                self.assertIn(k, hz)
            S.RESTART["broken"] = "boom"
            try:
                urllib.request.urlopen(req, timeout=10)
                self.fail("restart with broken code should be refused")
            except urllib.error.HTTPError as e:
                self.assertEqual(e.code, 409)
        finally:
            srv.shutdown()
            srv.server_close()
        out = subprocess.run([sys.executable, str(ROOT / "gameforge/studio/server.py"), "--check"], capture_output=True,
                             text=True, timeout=120, env={**os.environ, "STUDIO_NO_OPENCODE_FETCH": "1"})
        self.assertIn("STUDIO_CHECK_OK", out.stdout)

    def test_real_reexec_keeps_port_and_pid(self):
        """End to end: a real panel on a free port re-execs itself after POST /api/restart."""
        import socket
        with socket.socket() as so:
            so.bind(("127.0.0.1", 0))
            port = so.getsockname()[1]
        env = {**os.environ, "STUDIO_PORT": str(port), "STUDIO_NO_OPENCODE_FETCH": "1"}
        p = subprocess.Popen([sys.executable, str(ROOT / "gameforge/studio/server.py")], env=env, cwd=ROOT,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = f"http://127.0.0.1:{port}"

        def health():
            for _ in range(80):
                try:
                    return json.loads(urllib.request.urlopen(base + "/api/health", timeout=2).read())
                except Exception:
                    time.sleep(0.25)
            raise AssertionError("panel did not answer")
        try:
            h1 = health()
            req = urllib.request.Request(base + "/api/restart", data=b"{}", method="POST")
            urllib.request.urlopen(req, timeout=5).read()
            for _ in range(80):
                h2 = health()
                if h2["started"] != h1["started"]:
                    break
                time.sleep(0.25)
            self.assertNotEqual(h2["started"], h1["started"])
            self.assertEqual(h2["pid"], h1["pid"])               # same process, same terminal: nothing to restart by hand
        finally:
            p.terminate()
            p.wait(10)


if __name__ == "__main__":
    unittest.main()
