"""HTTPS certificate fallback (forge/net.py): a Python without root certificates still verifies, using certifi or
the system bundle instead of turning checks off; cert failures get an actionable hint; the probe stops early on them."""
import os
import ssl
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
from forge import net, probe as P  # noqa: E402

EMPTY = ssl.DefaultVerifyPaths(None, "/nonexistent/certs", "SSL_CERT_FILE", "/nonexistent/cert.pem",
                               "SSL_CERT_DIR", "/nonexistent/certs")


def cert_error():
    e = ssl.SSLCertVerificationError(1, "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: "
                                        "unable to get local issuer certificate")
    return urllib.error.URLError(e)


class NetTest(unittest.TestCase):
    def setUp(self):
        net.reset()
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("SSL_CERT_FILE", None)
        os.environ.pop("SSL_CERT_DIR", None)

    def tearDown(self):
        self.env.stop()
        net.reset()

    def test_default_store_kept_when_usable(self):
        with tempfile.NamedTemporaryFile(suffix=".pem") as f:
            paths = ssl.DefaultVerifyPaths(f.name, None, "SSL_CERT_FILE", f.name, "SSL_CERT_DIR", "")
            with mock.patch("ssl.get_default_verify_paths", return_value=paths):
                ctx = net.make_context()
        self.assertEqual(net.SOURCE, "default")
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)

    def test_empty_store_falls_back_and_still_verifies(self):
        bundle = next((f for f in net.SYSTEM_BUNDLES if os.path.isfile(f)), None)
        if not bundle:
            self.skipTest("no system bundle on this machine")
        with mock.patch("ssl.get_default_verify_paths", return_value=EMPTY), \
                mock.patch.object(net, "_certifi", return_value=None):
            ctx = net.make_context()
        self.assertTrue(net.SOURCE.startswith("system:"), net.SOURCE)
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(ctx.check_hostname)
        self.assertGreater(ctx.cert_store_stats()["x509_ca"], 10)

    def test_certifi_preferred(self):
        bundle = next((f for f in net.SYSTEM_BUNDLES if os.path.isfile(f)), None)
        if not bundle:
            self.skipTest("no bundle to stand in for certifi")
        with mock.patch("ssl.get_default_verify_paths", return_value=EMPTY), \
                mock.patch.object(net, "_certifi", return_value=bundle):
            net.make_context()
        self.assertTrue(net.SOURCE.startswith("certifi:"), net.SOURCE)

    def test_nothing_found_still_verifies(self):
        with mock.patch("ssl.get_default_verify_paths", return_value=EMPTY), \
                mock.patch.object(net, "candidates", return_value=[]), \
                mock.patch.object(net, "_keychain_export", return_value=None):
            ctx = net.make_context()
        self.assertEqual(net.SOURCE, "none")
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)

    def test_env_override_trusted(self):
        os.environ["SSL_CERT_FILE"] = "/some/corp.pem"
        with mock.patch("ssl.get_default_verify_paths", return_value=EMPTY):
            net.make_context()
        self.assertEqual(net.SOURCE, "default")

    def test_explain(self):
        msg = net.explain(cert_error())
        self.assertIn("证书", msg)
        self.assertIn("certifi", msg)
        self.assertIn("start.sh", msg)
        self.assertTrue(net.is_cert_error(cert_error()))
        self.assertFalse(net.is_cert_error(urllib.error.URLError("timed out")))
        self.assertIn("连不上", net.explain(urllib.error.URLError("timed out")))

    def test_probe_scan_stops_on_cert_error_with_hint(self):
        calls = []

        def boom(url, headers=None, timeout=20):
            calls.append(url)
            raise cert_error()

        with tempfile.TemporaryDirectory() as d, \
                mock.patch.dict(P.FETCH, {"json": boom}), \
                mock.patch.object(P, "_db_path", return_value=Path(d) / "probe.json"), \
                mock.patch.dict(os.environ, {"GAMEFORGE_PROBE_SLEEP": "0"}):
            r = P.scan(sources=["github", "hn"], queries=["a", "b", "c"], gap_list=[])
        self.assertEqual(len(calls), 1)                  # one failure is enough: no 20 more slow retries
        self.assertEqual(r["found"], 0)
        self.assertEqual(len(r["errors"]), 1)
        self.assertIn("证书", r["errors"][0])


if __name__ == "__main__":
    unittest.main()
