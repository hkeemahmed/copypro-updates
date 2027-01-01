"""Updates for a CopyPro on another PC: the newest installer is published as a GitHub release
(repo in the `update_repo` setting). The app asks before installing; nothing runs without the owner's click.

A release is accepted only when: its tag is a newer version (vX.Y.Z), it carries one CopyPro-Setup-*.exe asset,
and its notes give that file's SHA-256 ("sha256: <64 hex>"). The download is checked against that hash and size
before it is ever run, so a broken or swapped download is refused."""
import hashlib
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

from .errors import AppError

API = "https://api.github.com/repos/{repo}/releases/latest"
HOSTS = ("https://github.com/", "https://objects.githubusercontent.com/", "https://release-assets.githubusercontent.com/")
REPO_RE = re.compile(r"^[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}$")
UA = {"User-Agent": "CopyPro-updater", "Accept": "application/vnd.github+json"}


def parse_version(v):
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(v).strip())
    return tuple(int(x) for x in m.groups()) if m else None


def latest(repo, current, timeout=10):
    """The newer release as {version, url, size, sha256, name, notes}, or None when there is none (or no repo is set)."""
    if not repo:
        return None
    if not REPO_RE.match(repo):
        raise AppError("bad_value", "update_repo")
    try:
        with urllib.request.urlopen(urllib.request.Request(API.format(repo=repo), headers=UA), timeout=timeout) as r:
            rel = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:   # the repo has no release yet: nothing to install
            return None
        raise AppError("update_offline")
    except OSError:
        raise AppError("update_offline")
    ver = parse_version(rel.get("tag_name", ""))
    if not ver or ver <= parse_version(current):
        return None
    exes = [a for a in rel.get("assets", []) if re.fullmatch(r"CopyPro-Setup-[\d.]+\.exe", a.get("name", ""))]
    sha = re.search(r"sha256:\s*([0-9a-fA-F]{64})", rel.get("body") or "")
    if len(exes) != 1 or not sha or not exes[0].get("browser_download_url", "").startswith(HOSTS[0]):
        raise AppError("update_bad_release")
    a = exes[0]
    return {"version": ".".join(map(str, ver)), "url": a["browser_download_url"], "size": int(a["size"]),
            "sha256": sha.group(1).lower(), "name": a["name"], "notes": (rel.get("body") or "").split("sha256:")[0].strip()[:600]}


def download(info, folder, progress=None, timeout=30):
    """The installer saved in folder, checked against the release's size and SHA-256; raises if it does not match."""
    if not info["url"].startswith(HOSTS[0]):
        raise AppError("update_bad_release")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / Path(info["name"]).name
    part = out.with_suffix(".part")
    h, got = hashlib.sha256(), 0
    try:
        with urllib.request.urlopen(urllib.request.Request(info["url"], headers={"User-Agent": UA["User-Agent"]}), timeout=timeout) as r:
            if not r.geturl().startswith(HOSTS):   # GitHub sends release files from its own download hosts only
                raise AppError("update_bad_release")
            with open(part, "wb") as f:
                while chunk := r.read(1 << 16):
                    got += len(chunk)
                    if got > info["size"]:
                        raise AppError("update_bad_file")
                    h.update(chunk)
                    f.write(chunk)
                    if progress:
                        progress(got, info["size"])
    except OSError:
        part.unlink(missing_ok=True)
        raise AppError("update_offline")
    except AppError:
        part.unlink(missing_ok=True)
        raise
    if got != info["size"] or h.hexdigest() != info["sha256"]:
        part.unlink(missing_ok=True)
        raise AppError("update_bad_file")
    os.replace(part, out)
    return out


def install(installer, exe):
    """Run the checked installer silently in a detached shell, then start CopyPro again; the caller quits right after."""
    cmd = f'start "" /wait "{installer}" /SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS & start "" "{exe}"'
    # one string, not a list: a list is quoted with \" which cmd does not understand (the installer never started)
    subprocess.Popen(f'cmd /s /c "{cmd}"', creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                     close_fds=True)
