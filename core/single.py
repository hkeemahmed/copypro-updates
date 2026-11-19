"""One CopyPro at a time. A second launch (desktop shortcut, «فتح بـ CopyPro») only hands its files to the running
window and leaves, before any heavy import (pywebview, PyMuPDF), and wakes the running one at once."""
import json
import os
import time
import uuid
import zlib
from pathlib import Path

import win32api
import win32event
import winerror

HOME = Path(os.environ.get("COPYPRO_HOME") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "CopyPro2")
# another data folder (COPYPRO_HOME, used by tests) is another CopyPro: its own lock and wake-up names
_TAG = "-%08x" % zlib.crc32(str(HOME).lower().encode()) if os.environ.get("COPYPRO_HOME") else ""
MUTEX, WAKE = "Local\\CopyPro2-single-instance" + _TAG, "Local\\CopyPro2-wake" + _TAG
_held = None   # the mutex handle, kept for the life of the first CopyPro


def claim():
    """True for the first CopyPro (it now owns the mutex); False when one is already running."""
    global _held
    _held = win32event.CreateMutex(None, False, MUTEX)
    return win32api.GetLastError() != winerror.ERROR_ALREADY_EXISTS


def post_open(inbox_dir, paths):
    """Queue files to open (an empty list just asks the running window to come to the front), then wake it."""
    inbox_dir = Path(inbox_dir)
    inbox_dir.mkdir(parents=True, exist_ok=True)
    tmp = inbox_dir / f"{time.time_ns()}-{uuid.uuid4().hex[:8]}.tmp"   # Windows clock ticks are coarse
    tmp.write_text(json.dumps([str(Path(p).resolve()) for p in paths]), "utf-8")
    os.replace(tmp, tmp.with_suffix(".json"))   # atomic: the reader never sees half a request
    try:
        ev = win32event.OpenEvent(win32event.EVENT_MODIFY_STATE, False, WAKE)
        win32event.SetEvent(ev)
        win32api.CloseHandle(ev)
    except win32api.error:
        pass   # no CopyPro listening yet: it reads the inbox when it starts


def wake_event():
    """Auto-reset event the running CopyPro waits on instead of sleeping (see Store.start_watcher)."""
    return win32event.CreateEvent(None, False, False, WAKE)
