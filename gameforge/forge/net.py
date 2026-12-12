"""HTTPS for the workshop with certificate checks that survive a Python without root certificates.

Homebrew or python.org Python on macOS often has an OpenSSL whose default certificate file is missing
(cafile=None, an empty certs folder), so every https request fails with CERTIFICATE_VERIFY_FAILED
"unable to get local issuer certificate". Verification is never turned off here. When the default store
is empty, the first of these that exists is loaded instead:

  1. certifi's bundle (if the package is installed)
  2. the system bundle at /etc/ssl/cert.pem (macOS, most Linux) or other common Linux paths
  3. macOS only: the system root keychain exported with `security find-certificate -a -p`, cached once

`urlopen(req, timeout)` is a drop-in for urllib.request.urlopen; `explain(exc)` turns a network error into
one line in Chinese that says what to do.
"""
import os
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

SYSTEM_BUNDLES = ["/etc/ssl/cert.pem", "/private/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt",
                  "/etc/pki/tls/certs/ca-bundle.crt", "/etc/ssl/ca-bundle.pem"]
KEYCHAINS = ["/System/Library/Keychains/SystemRootCertificates.keychain", "/Library/Keychains/System.keychain"]
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "gameforge" / "macos-roots.pem"

_CTX = None
SOURCE = ""          # where the trusted roots came from, for messages and tests


def _default_store_usable():
    if os.environ.get("SSL_CERT_FILE") or os.environ.get("SSL_CERT_DIR"):
        return True                                   # the user pointed OpenSSL somewhere: trust that
    p = ssl.get_default_verify_paths()
    if p.cafile and os.path.isfile(p.cafile):
        return True
    if p.capath and os.path.isdir(p.capath):
        try:
            return any(n.endswith((".0", ".pem", ".crt")) for n in os.listdir(p.capath))
        except OSError:
            return False
    return False


def _certifi():
    try:
        import certifi                                # noqa: WPS433 (optional)
        f = certifi.where()
        return f if os.path.isfile(f) else None
    except Exception:
        return None


def _keychain_export():
    if sys.platform != "darwin":
        return None
    try:
        if CACHE.is_file() and CACHE.stat().st_size > 1000:
            return str(CACHE)
        out = subprocess.run(["/usr/bin/security", "find-certificate", "-a", "-p", *KEYCHAINS],
                             capture_output=True, text=True, timeout=20).stdout
        if "BEGIN CERTIFICATE" not in out:
            return None
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(out)
        return str(CACHE)
    except Exception:
        return None


def candidates():
    """Fallback bundles in the order they are tried (only those that exist)."""
    out = []
    c = _certifi()
    if c:
        out.append(("certifi", c))
    out += [("system", f) for f in SYSTEM_BUNDLES if os.path.isfile(f)]
    return out


def make_context():
    """A verifying SSLContext. Never CERT_NONE."""
    global SOURCE
    ctx = ssl.create_default_context()
    if _default_store_usable():
        SOURCE = "default"
        return ctx
    for name, f in candidates():
        try:
            ctx.load_verify_locations(cafile=f)
            SOURCE = f"{name}:{f}"
            return ctx
        except (ssl.SSLError, OSError):
            continue
    k = _keychain_export()
    if k:
        try:
            ctx.load_verify_locations(cafile=k)
            SOURCE = f"keychain:{k}"
            return ctx
        except (ssl.SSLError, OSError):
            pass
    SOURCE = "none"
    return ctx                                        # still verifies; requests fail with explain()'s hint


def context():
    global _CTX
    if _CTX is None:
        _CTX = make_context()
    return _CTX


def reset():
    global _CTX
    _CTX = None


def urlopen(req, timeout=20):
    if isinstance(req, str):
        req = urllib.request.Request(req)
    if not req.full_url.lower().startswith("https:"):
        return urllib.request.urlopen(req, timeout=timeout)
    return urllib.request.urlopen(req, timeout=timeout, context=context())


def is_cert_error(e):
    r = getattr(e, "reason", e)
    return isinstance(r, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(e)


def explain(e):
    """One line: what failed and what to do."""
    if is_cert_error(e):
        py = sys.executable
        return ("HTTPS 证书校验失败：这台电脑的 Python 找不到根证书（已试过默认证书、certifi、/etc/ssl/cert.pem"
                f"{'、系统钥匙串' if sys.platform == 'darwin' else ''}）。可在终端运行 `{py} -m pip install certifi`"
                "（Homebrew 的 Python 也可以 `brew reinstall ca-certificates openssl@3`），然后重启工坊 start.sh。"
                "若在公司网络里有代理改写证书，把代理的根证书路径设到环境变量 SSL_CERT_FILE。")
    if isinstance(e, urllib.error.HTTPError):
        if e.code in (403, 429):
            return f"HTTP {e.code}：请求太频繁被限流，过几分钟再扫；GitHub 可设 GITHUB_TOKEN 提高额度。"
        return f"HTTP {e.code} {e.reason}"
    if isinstance(e, urllib.error.URLError):
        return f"连不上网络：{e.reason}。检查网络或代理后再试。"
    return f"{type(e).__name__} {str(e)[:80]}"
