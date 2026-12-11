"""The OpenCode the workshop ships with: a pinned build fetched into the workspace, so nobody has to install it.

OpenCode publishes one self-contained binary per platform on npm (`opencode-<os>-<arch>`, a tarball holding
`package/bin/opencode`, about 180-220 MB, no Node needed). We download the pinned version's tarball straight from the
registry (npmmirror.com as a fallback for networks where npmjs.org is slow), check its sha512 against the registry's
integrity field, and unpack only that binary to `.tools/opencode/<version>/opencode` in the workspace (git-ignored).

  python3 gameforge/studio/opencode_bundle.py          # fetch now, with progress on stdout
The studio server calls ensure_async() at start, so normally this happens by itself on the first launch.
"""
import base64
import hashlib
import json
import os
import platform
import shutil
import sys
import tarfile
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

VERSION = "1.19.6"
WORKSHOP = Path(__file__).resolve().parent.parent.parent
TOOLS = WORKSHOP / ".tools" / "opencode"
REGISTRIES = ["https://registry.npmjs.org", "https://registry.npmmirror.com"]

STATE = {"state": "idle", "done": 0, "total": 0, "error": "", "source": ""}
_LOCK = threading.Lock()


def package_name():
    sysname = {"darwin": "darwin", "linux": "linux", "win32": "windows"}.get(sys.platform)
    m = platform.machine().lower()
    arch = "arm64" if m in ("arm64", "aarch64") else "x64" if m in ("x86_64", "amd64") else None
    if not sysname or not arch:
        return None
    return f"opencode-{sysname}-{arch}"


def binary_path():
    return TOOLS / VERSION / ("opencode.exe" if sys.platform == "win32" else "opencode")


def bundled():
    p = binary_path()
    return str(p) if p.is_file() and os.access(p, os.X_OK) else None


def status():
    s = dict(STATE)
    if bundled():
        s["state"] = "ready"
    s.update(version=VERSION, package=package_name(), path=str(binary_path()))
    return s


def _get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "gameforge-studio", "Accept": "application/json"})
    try:
        from forge import net        # verifying context that falls back to certifi / system roots
    except ImportError:
        return urllib.request.urlopen(req, timeout=timeout)
    return net.urlopen(req, timeout=timeout)


def _fetch(log=None):
    pkg = package_name()
    if not pkg:
        raise RuntimeError(f"这台电脑的系统/架构（{sys.platform} {platform.machine()}）没有现成的 OpenCode 包")
    errors = []
    for reg in REGISTRIES:
        try:
            meta = json.load(_get(f"{reg}/{pkg}/{VERSION}"))
            url, integrity = meta["dist"]["tarball"], meta["dist"]["integrity"]
            algo, _, b64 = integrity.partition("-")
            want = base64.b64decode(b64)
            STATE.update(source=reg.split("//")[1], done=0, total=0)
            with tempfile.TemporaryDirectory(dir=WORKSHOP / ".tools") as tmp:
                tgz = Path(tmp) / "pkg.tgz"
                h = hashlib.new(algo)
                with _get(url, timeout=60) as r, open(tgz, "wb") as f:
                    STATE["total"] = int(r.headers.get("Content-Length") or 0)
                    last = 0
                    while True:
                        chunk = r.read(1 << 20)
                        if not chunk:
                            break
                        f.write(chunk)
                        h.update(chunk)
                        STATE["done"] += len(chunk)
                        if log and time.time() - last > 2:
                            last = time.time()
                            log(f"  {STATE['done'] >> 20} / {STATE['total'] >> 20} MB")
                if h.digest() != want:
                    raise RuntimeError("下载的文件校验不对（sha512 不符）")
                name = "package/bin/" + binary_path().name
                with tarfile.open(tgz) as t:
                    member = t.getmember(name)
                    src = t.extractfile(member)
                    out = Path(tmp) / binary_path().name
                    with open(out, "wb") as f:
                        shutil.copyfileobj(src, f)
                os.chmod(out, 0o755)
                binary_path().parent.mkdir(parents=True, exist_ok=True)
                os.replace(out, binary_path())
            return
        except Exception as e:  # try the next registry
            msg = str(e)
            if "CERTIFICATE_VERIFY_FAILED" in msg:
                try:
                    from forge import net
                    msg = net.explain(e)
                except ImportError:
                    pass
            errors.append(f"{reg.split('//')[1]}：{msg}")
            if log:
                log(f"  {errors[-1]}")
    raise RuntimeError("；".join(errors))


def ensure(log=None):
    """Fetch the pinned OpenCode if the workspace doesn't have it yet. Returns its path."""
    with _LOCK:
        if bundled():
            return bundled()
        (WORKSHOP / ".tools").mkdir(exist_ok=True)
        STATE.update(state="downloading", error="", done=0, total=0)
        try:
            _fetch(log)
        except Exception as e:
            STATE.update(state="error", error=str(e))
            raise
        STATE.update(state="ready")
        return bundled()


def ensure_async():
    """Start fetching in the background unless it's there or already in flight."""
    if bundled() or STATE["state"] == "downloading":
        return status()
    STATE["state"] = "downloading"      # claimed before the thread starts, so a second click doesn't start another
    STATE["error"] = ""

    def run():
        try:
            ensure()
        except Exception:
            pass
    threading.Thread(target=run, daemon=True).start()
    return status()


if __name__ == "__main__":
    if bundled():
        print(f"OpenCode {VERSION} 已就绪：{bundled()}")
        sys.exit(0)
    print(f"下载 OpenCode {VERSION}（{package_name()}）到 {binary_path()} …")
    try:
        p = ensure(log=print)
    except Exception as e:
        print(f"失败：{e}")
        sys.exit(1)
    print(f"好了：{p}")
