"""core/update.py without the network: urlopen is replaced by canned GitHub answers."""
import hashlib
import io
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import update  # noqa: E402
from core.errors import AppError  # noqa: E402

PAYLOAD = b"MZ fake installer bytes" * 1000
SHA = hashlib.sha256(PAYLOAD).hexdigest()


class Resp(io.BytesIO):
    def __init__(self, data, url):
        super().__init__(data)
        self._url = url

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def fake(release, file_bytes=PAYLOAD, file_host="https://objects.githubusercontent.com/x"):
    def urlopen(req, timeout=None):
        url = req.full_url
        if url.startswith("https://api.github.com/"):
            return Resp(json.dumps(release).encode(), url)
        return Resp(file_bytes, file_host)
    update.urllib.request.urlopen = urlopen


def release(tag="v2.9.5", body=f"إصلاحات\nsha256: {SHA}", size=len(PAYLOAD), name="CopyPro-Setup-2.9.5.exe"):
    return {"tag_name": tag, "body": body, "assets": [{"name": name, "size": size,
            "browser_download_url": f"https://github.com/o/r/releases/download/{tag}/{name}"}]}


def expect(code, fn, *a):
    try:
        fn(*a)
    except AppError as e:
        assert e.code == code, (e.code, code)
        return
    raise AssertionError(f"expected {code}")


def test_install_runs():
    """The real command line, with stand-ins for the installer and the app: both must start (paths with a space)."""
    import time
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "a folder"
        d.mkdir()
        for name, mark in (("setup.cmd", "installed"), ("app.cmd", "started")):
            (d / name).write_text(f'@echo ok > "%~dp0{mark}"\n@exit\n')
        update.install(d / "setup.cmd", d / "app.cmd")
        end = time.time() + 20
        while time.time() < end and not (d / "started").exists():
            time.sleep(0.2)
        assert (d / "installed").exists() and (d / "started").exists(), "the installer command did not run"
        time.sleep(0.5)   # let cmd leave the folder before it is removed


def test_all():
    test_install_runs()
    real = update.urllib.request.urlopen
    tmp = Path(tempfile.mkdtemp())
    try:
        assert update.parse_version("v2.10.0") > update.parse_version("2.9.4")
        assert update.latest("", "2.9.4") is None                          # no repo set: never asks the network
        expect("bad_value", update.latest, "not a repo", "2.9.4")
        fake(release())
        info = update.latest("o/r", "2.9.4")
        assert info["version"] == "2.9.5" and info["sha256"] == SHA and info["notes"] == "إصلاحات"
        assert update.latest("o/r", "2.9.5") is None and update.latest("o/r", "3.0.0") is None   # same / older
        path = update.download(info, tmp)
        assert path.read_bytes() == PAYLOAD and not list(tmp.glob("*.part"))
        fake(release(), file_bytes=PAYLOAD[:-1] + b"X")                     # swapped byte: hash fails
        expect("update_bad_file", update.download, info, tmp / "b")
        assert not list((tmp / "b").glob("*"))                             # nothing left to run
        fake(release(), file_host="https://evil.example/x")                # redirected elsewhere
        expect("update_bad_release", update.download, info, tmp / "c")
        fake(release(body="no hash here"))
        expect("update_bad_release", update.latest, "o/r", "2.9.4")       # unsigned release: refused
        fake(release(name="setup.exe"))
        expect("update_bad_release", update.latest, "o/r", "2.9.4")
    finally:
        update.urllib.request.urlopen = real
    print("all update checks passed")


if __name__ == "__main__":
    test_all()
