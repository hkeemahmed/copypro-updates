"""Workspace storage: settings, files, import log, print-job records, folder watching."""
import hashlib
import json
import os
import shutil
import sqlite3
import threading
import time
import uuid
from pathlib import Path

from . import pdftools
from .errors import AppError

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp", ".gif"}
OFFICE_EXT = {".doc", ".docx", ".docm", ".dot", ".dotx", ".rtf", ".odt", ".txt",
              ".xls", ".xlsx", ".xlsm", ".ods", ".csv",
              ".ppt", ".pptx", ".pps", ".ppsx", ".odp"}
HEIC_EXT = {".heic", ".heif"}   # iPhone photos: turned into JPEG on import, the rest of the app never sees HEIC
SUPPORTED = {".pdf"} | IMG_EXT | OFFICE_EXT | HEIC_EXT
TEMP_EXT = {".part", ".crdownload", ".tmp", ".download", ".partial"}

HOME = Path.home()
DEFAULTS = {
    "lang": "ar",
    "theme": "light",
    "telegram_watch": False,
    "telegram_folder": str(HOME / "Downloads" / "Telegram Desktop"),
    "telegram_since": 0,
    "whatsapp_watch": False,
    "whatsapp_folder": str(HOME / "Downloads"),
    "whatsapp_since": 0,
    "max_dpi": 300,
    "engine": "gdi",           # gdi | pcl | ps | pdf — default for printers without their own choice
    "engines": {},             # printer name -> engine, chosen after a good test page
    "chunk": 20,               # sheets per spooler job (resume-after-jam granularity)
    "cleanup_days": 0,         # auto-delete workspace files older than this many days (0 = off)
    "auto_delete_printed": True,   # delete a file a minute after it printed (core/printing.PrintManager)
    "presets": [],             # ready print buttons: [{"name": str, "opts": {...print options}}]
    "open_with": True,         # «فتح بـ CopyPro» in the Windows right-click menu
    "update_repo": "hkeemahmed/copypro-updates",   # GitHub releases with new installers (core/update.py); "" = no checks
    "mobile": False,           # phone companion page on the local network (core/mobile.py)
    "mobile_pin": "",          # 6 digits, made the first time the phone page is turned on
    "mobile_port": 8770,
    "drop": False,             # customers send files by scanning a QR (no PIN, upload only)
    "drop_daily": False,       # the QR link changes every day
    "drop_secret": "",
    "startup": False,
    "tray": True,
    "simulate": False,
    "shop_name": "",           # shown under the CopyPro name; set in the first-run wizard
    "setup_done": False,       # the first-run wizard ran (or was skipped)
    "prices": {"mono1": 250, "mono2": 375, "color1": 1000, "color2": 1750,
               "lamination": 1000, "spiral": 2000, "currency": "د.ع"},
    # ID cards on A4 (core/idcards.py): kind -> [width mm, height mm, sides]. residence/ration are placeholders until measured.
    "id_sizes": {"unified": [86, 54, 2], "passport": [125, 88, 1], "residence": [86, 54, 2], "ration": [125, 88, 2]},
    "id_spacing": {"margin": 5, "gap": 4},   # mm: page edge to card, card to card
    "id_front": "right",                     # front side's place on a row: right | left
    "id_cut_lines": True,                    # thin grey frame around each card on the sheet, to cut along
    "inbox_style": 1,                        # look of the «الوارد» file list: 1-9 (web/app.css .ist-N)
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def unique_path(folder, name):
    p = Path(folder) / name
    stem, ext, i = p.stem, p.suffix, 2
    while p.exists():
        p = Path(folder) / f"{stem} ({i}){ext}"
        i += 1
    return p


class Store:
    def __init__(self, home):
        self.home = Path(home)
        self.files_dir = self.home / "files"
        self.out_dir = self.home / "outputs"
        self.tmp_dir = self.home / "tmp"
        self.undo_dir = self.home / "undo"
        self.inbox_dir = self.home / "inbox"      # files sent with «فتح بـ CopyPro» from Windows
        self.on_open = None                       # app hook: bring the window to the front
        self.wake_event = None                    # set by the app (core/single.py): wakes the watcher early
        for d in (self.files_dir, self.out_dir, self.tmp_dir, self.undo_dir, self.inbox_dir):
            d.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.home / "copypro.db", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS files(id INTEGER PRIMARY KEY, name TEXT, path TEXT, sha TEXT,
            kind TEXT, pages INTEGER, size INTEGER, source TEXT, sender TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS imports(id INTEGER PRIMARY KEY, file_id INTEGER, name TEXT,
            source TEXT, sender TEXT, time REAL, status TEXT, note TEXT);
        CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, name TEXT, printer TEXT,
            sheets INTEGER, faces INTEGER, color INTEGER, duplex INTEGER, status TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS seen(path TEXT PRIMARY KEY, mtime REAL);
        """)
        # 2.10: the name as received (Word/PowerPoint files are stored converted to PDF), so the list shows the real type
        if "orig" not in {r[1] for r in self.db.execute("PRAGMA table_info(files)")}:
            self.db.execute("ALTER TABLE files ADD COLUMN orig TEXT")
            self.db.execute("UPDATE files SET orig=(SELECT name FROM imports WHERE file_id=files.id AND status='ok' ORDER BY id LIMIT 1)")
            self.db.commit()
        # 2.12: when the file was last printed (NULL = not yet; 0 = older than this column, state unknown)
        if "printed" not in {r[1] for r in self.db.execute("PRAGMA table_info(files)")}:
            self.db.execute("ALTER TABLE files ADD COLUMN printed REAL")
            self.db.execute("UPDATE files SET printed=0")
            self.db.commit()
        # 2.16: which tab owns the file: NULL = «الوارد», "ids" = photos for «الهويات» (kept out of the Inbox)
        if "area" not in {r[1] for r in self.db.execute("PRAGMA table_info(files)")}:
            self.db.execute("ALTER TABLE files ADD COLUMN area TEXT")
            self.db.commit()
        self.settings_path = self.home / "settings.json"
        self._settings = self._load_settings()
        self.events, self.seq = [], 0

    # ---------- settings ----------
    def _load_settings(self):
        s = json.loads(json.dumps(DEFAULTS))
        try:
            saved = json.loads(self.settings_path.read_text("utf-8"))
            prices = {**s["prices"], **saved.pop("prices", {})}
            id_sizes = {**s["id_sizes"], **saved.pop("id_sizes", {})}
            id_spacing = {**s["id_spacing"], **saved.pop("id_spacing", {})}
            saved.setdefault("setup_done", True)   # a PC set up before the wizard existed never sees it
            s.update(saved)
            s["prices"], s["id_sizes"], s["id_spacing"] = prices, id_sizes, id_spacing
        except (OSError, ValueError):
            pass
        return s

    def settings(self):
        return json.loads(json.dumps(self._settings))

    def update_settings(self, changes):
        with self.lock:
            for k, v in changes.items():
                if k not in DEFAULTS:
                    raise AppError("bad_value", k)
                if k in ("prices", "id_sizes", "id_spacing"):
                    v = {**self._settings[k], **v}
                if k == "id_spacing" and not all(
                        isinstance(v.get(n), (int, float)) and 0 <= v[n] <= 30 for n in ("margin", "gap")):
                    raise AppError("bad_value", k)   # mm; same limits as idcards.SPACING_MAX
                if (k == "shop_name" and (not isinstance(v, str) or len(v) > 60)) or (k == "setup_done" and not isinstance(v, bool)):
                    raise AppError("bad_value", k)
                if k == "prices" and not all(isinstance(v.get(n), (int, float)) and 0 <= v[n] <= 10 ** 7
                                             for n in ("mono1", "mono2", "color1", "color2")):
                    raise AppError("bad_value", k)
                if (k == "id_front" and v not in ("right", "left")) or (k == "id_cut_lines" and not isinstance(v, bool)):
                    raise AppError("bad_value", k)
                if k == "inbox_style" and (type(v) is not int or not 1 <= v <= 9):
                    raise AppError("bad_value", k)
                # turning watching on: only files that arrive from now on are imported
                if k in ("telegram_watch", "whatsapp_watch") and v and not self._settings[k]:
                    self._settings[k.replace("watch", "since")] = time.time()
                self._settings[k] = v
            tmp = self.settings_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._settings, ensure_ascii=False, indent=1), "utf-8")
            os.replace(tmp, self.settings_path)  # atomic: never leaves a half-written settings file
        return self.settings()

    # ---------- events for the UI ----------
    def emit(self, kind, **data):
        with self.lock:
            self.seq += 1
            self.events.append({"seq": self.seq, "kind": kind, **data})
            self.events = self.events[-200:]

    def poll(self, since):
        with self.lock:
            return {"seq": self.seq, "events": [e for e in self.events if e["seq"] > since]}

    # ---------- files ----------
    def list_files(self):
        with self.lock:
            return [dict(r) for r in self.db.execute("SELECT * FROM files ORDER BY created DESC")]

    def get_file(self, fid):
        with self.lock:
            r = self.db.execute("SELECT * FROM files WHERE id=?", (fid,)).fetchone()
        if not r or not Path(r["path"]).exists():
            raise AppError("file_not_found")
        return dict(r)

    def _log(self, file_id, name, source, sender, status, note=""):
        self.db.execute("INSERT INTO imports(file_id,name,source,sender,time,status,note) VALUES(?,?,?,?,?,?,?)",
                        (file_id, name, source, sender, time.time(), status, note))
        self.db.commit()

    def import_path(self, src, source="manual", sender="", force=False, name=None):
        src = Path(src)
        name = name or src.name
        ext = src.suffix.lower()
        if ext not in SUPPORTED:
            raise AppError("unsupported_type", name)
        digest = sha256(src)
        with self.lock:
            dup = self.db.execute("SELECT * FROM files WHERE sha=?", (digest,)).fetchone()
            if dup and not force:
                self._log(dup["id"], name, source, sender, "dup", dup["name"])
                return {"status": "dup", "name": name, "dup_of": dict(dup), "source": source}
        if ext in OFFICE_EXT:
            self.emit("converting", name=name)
            dest = unique_path(self.files_dir, Path(name).stem + ".pdf")
            try:
                pdftools.office_to_pdf(src, dest)
            except AppError as e:
                with self.lock:
                    self._log(None, name, source, sender, "error", e.code)
                raise
        elif ext in HEIC_EXT:
            dest = unique_path(self.files_dir, Path(name).stem + ".jpg")
            try:
                pdftools.heic_to_jpeg(src, dest)
            except AppError as e:
                with self.lock:
                    self._log(None, name, source, sender, "error", e.code)
                raise
        else:
            dest = unique_path(self.files_dir, name)
            shutil.copy2(src, dest)
        try:
            kind, pages = pdftools.inspect(dest)
        except AppError as e:
            dest.unlink(missing_ok=True)
            with self.lock:
                self._log(None, name, source, sender, "error", e.code)
            raise
        return self._add(dest, dest.name, kind, pages, source, sender, digest, name)

    def _add(self, path, name, kind, pages, source, sender, digest, orig_name=None):
        with self.lock:
            cur = self.db.execute(
                "INSERT INTO files(name,path,sha,kind,pages,size,source,sender,created,orig,area) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (name, str(path), digest, kind, pages, Path(path).stat().st_size, source, sender, time.time(), orig_name or name,
                 "mobile" if source == "mobile" else None))   # 2.21: everything from a phone lands in the «الموبايل» tab
            fid = cur.lastrowid
            self._log(fid, orig_name or name, source, sender, "ok")
            row = self.get_file(fid)
        self.emit("imported", file=row, source=source)
        return {"status": "ok", "file": row}

    def import_bytes(self, name, data, source="manual", force=False, sender=""):
        tmp = unique_path(self.tmp_dir, Path(name).name)
        tmp.write_bytes(data)
        try:
            return self.import_path(tmp, source, sender, force, name=Path(name).name)
        finally:
            tmp.unlink(missing_ok=True)

    def add_output(self, path, source="tool"):
        """Register a file a tool just wrote into files_dir."""
        kind, pages = pdftools.inspect(path)
        return self._add(path, Path(path).name, kind, pages, source, "", sha256(path))["file"]

    def new_output_path(self, name):
        return unique_path(self.files_dir, name)

    def rename_file(self, fid, new_name):
        f = self.get_file(fid)
        new_name = new_name.strip()
        if not new_name or any(c in new_name for c in '\\/:*?"<>|'):
            raise AppError("bad_name")
        ext = Path(f["path"]).suffix
        if not new_name.lower().endswith(ext.lower()):
            new_name += ext
        dest = unique_path(self.files_dir, new_name)
        os.replace(f["path"], dest)
        with self.lock:
            self.db.execute("UPDATE files SET name=?, path=? WHERE id=?", (dest.name, str(dest), fid))
            self.db.commit()
        return self.get_file(fid)

    def delete_files(self, ids):
        n = 0
        with self.lock:
            for fid in ids:
                r = self.db.execute("SELECT path FROM files WHERE id=?", (fid,)).fetchone()
                if not r:
                    continue
                Path(r["path"]).unlink(missing_ok=True)
                shutil.rmtree(self.undo_dir / str(fid), ignore_errors=True)
                self.db.execute("DELETE FROM files WHERE id=?", (fid,))
                n += 1
            self.db.commit()
        return n

    def cleanup_old(self):
        """Auto-clean: delete workspace files older than `cleanup_days` (0 = off)."""
        days = int(self._settings.get("cleanup_days") or 0)
        if days <= 0:
            return 0
        with self.lock:
            ids = [r["id"] for r in self.db.execute("SELECT id FROM files WHERE created < ?", (time.time() - days * 86400,))]
        n = self.delete_files(ids)
        if n:
            self.emit("cleaned", n=n)
        return n

    # ---------- page editing with undo ----------
    UNDO_DEPTH = 20

    def _replace_content(self, fid, f, new_file):
        """Swap file `fid` for `new_file` (a finished file); the old one goes to the undo stack first."""
        stack = self.undo_dir / str(fid)
        stack.mkdir(parents=True, exist_ok=True)
        old = Path(f["path"])
        # sequence number, not a timestamp: two quick edits must never share a name
        seq = max((int(p.stem) for p in stack.iterdir() if p.stem.isdigit()), default=0) + 1
        shutil.copy2(old, stack / f"{seq:06d}{old.suffix}")
        for extra in sorted(stack.iterdir())[:-self.UNDO_DEPTH]:
            extra.unlink(missing_ok=True)
        return self._swap(fid, old, Path(new_file))

    def _swap(self, fid, old, new_file):
        dest = old if old.suffix.lower() == new_file.suffix.lower() else unique_path(self.files_dir, old.stem + new_file.suffix)
        os.replace(new_file, dest)
        if dest != old:
            old.unlink(missing_ok=True)
        kind, pages = pdftools.inspect(dest)
        with self.lock:
            self.db.execute("UPDATE files SET name=?, path=?, kind=?, pages=?, size=?, sha=? WHERE id=?",
                            (dest.name, str(dest), kind, pages, dest.stat().st_size, sha256(dest), fid))
            self.db.commit()
        return self.get_file(fid)

    def undo_count(self, fid):
        stack = self.undo_dir / str(fid)
        return len(list(stack.iterdir())) if stack.is_dir() else 0

    def page_op(self, fid, op, pages=(), angle=0, order=None):
        """rotate / delete / duplicate selected pages, or move (order = new order of old page indexes)."""
        f = self.get_file(fid)
        n = f["pages"]
        sel = sorted({int(p) for p in pages or []})
        if any(not 0 <= p < n for p in sel):
            raise AppError("page_out_of_range")
        rot = {}
        if op == "move":
            new_order = [int(i) for i in order or []]
            if sorted(new_order) != list(range(n)):
                raise AppError("bad_value", "order")
        elif not sel:
            raise AppError("no_pages_selected")
        elif op == "rotate":
            if int(angle) not in (90, 180, 270, -90):
                raise AppError("bad_choice", angle)
            new_order, rot = list(range(n)), {p: int(angle) for p in sel}
        elif op == "delete":
            if len(sel) >= n:
                raise AppError("cannot_delete_all_pages")
            new_order = [i for i in range(n) if i not in sel]
        elif op == "duplicate":
            new_order = [i for i in range(n) for _ in range(2 if i in sel else 1)]
        else:
            raise AppError("bad_choice", op)
        tmp = unique_path(self.tmp_dir, f"edit-{fid}.pdf")
        pdftools.rebuild(f["path"], tmp, new_order, rot)
        return self._replace_content(fid, f, tmp)

    def stack_pages(self, fid):
        """Landscape → portrait (2 per sheet) on the same file, undoable like any page edit."""
        f = self.get_file(fid)
        tmp = unique_path(self.tmp_dir, f"edit-{fid}.pdf")
        info = pdftools.stack_landscape(f["path"], tmp)
        return info, self._replace_content(fid, f, tmp)

    def clean_pages(self, fid, pages, mode, opts=None):
        """Clean / cut out / straighten the chosen pages (all when empty) of the same file, undoable."""
        f = self.get_file(fid)
        tmp = unique_path(self.tmp_dir, f"edit-{fid}.pdf")
        pdftools.clean_pages(f["path"], tmp, [int(p) for p in pages or []], mode, opts)
        return self._replace_content(fid, f, tmp)

    def page_undo(self, fid):
        f = self.get_file(fid)
        stack = self.undo_dir / str(fid)
        backups = sorted(stack.iterdir()) if stack.is_dir() else []
        if not backups:
            raise AppError("nothing_to_undo")
        tmp = unique_path(self.tmp_dir, backups[-1].name)
        os.replace(backups[-1], tmp)
        return self._swap(fid, Path(f["path"]), tmp)

    def delete_all(self):
        with self.lock:
            ids = [r["id"] for r in self.db.execute("SELECT id FROM files")]
        return self.delete_files(ids)

    def import_log(self):
        with self.lock:
            rows = self.db.execute("""SELECT i.*, f.id AS in_ws FROM imports i
                                      LEFT JOIN files f ON f.id = i.file_id ORDER BY i.time DESC LIMIT 2000""")
            return [dict(r) for r in rows]

    def clear_log(self):
        with self.lock:
            self.db.execute("DELETE FROM imports")
            self.db.commit()

    # ---------- print-job records ----------
    def record_job(self, name, printer, sheets, faces, color, duplex):
        with self.lock:
            cur = self.db.execute("INSERT INTO jobs(name,printer,sheets,faces,color,duplex,status,created) "
                                  "VALUES(?,?,?,?,?,?,?,?)",
                                  (name, printer, sheets, faces, int(color), int(duplex), "queued", time.time()))
            self.db.commit()
            return cur.lastrowid

    def set_area(self, ids, area):
        if area not in (None, "ids", "mobile"):
            raise AppError("bad_value", "area")
        with self.lock:
            self.db.executemany("UPDATE files SET area=? WHERE id=?", [(area, int(i)) for i in ids])
            self.db.commit()
        return len(ids)

    def mark_printed(self, ids):
        ids = [int(i) for i in ids if i]
        if not ids:
            return
        with self.lock:
            self.db.executemany("UPDATE files SET printed=? WHERE id=?", [(time.time(), i) for i in ids])
            self.db.commit()
        self.emit("printed", ids=ids)

    def set_job_status(self, rid, status):
        with self.lock:
            self.db.execute("UPDATE jobs SET status=? WHERE id=?", (status, rid))
            self.db.commit()

    def stats(self):
        midnight = time.mktime(time.localtime()[:3] + (0, 0, 0, 0, 0, -1))
        with self.lock:
            f = self.db.execute("SELECT COUNT(*) n, COALESCE(SUM(pages),0) p FROM files").fetchone()
            j = self.db.execute("SELECT COUNT(*) n, COALESCE(SUM(sheets),0) s FROM jobs "
                                "WHERE created>=? AND status!='cancelled'", (midnight,)).fetchone()
        return {"files": f["n"], "pages": f["p"], "jobs_today": j["n"], "sheets_today": j["s"]}

    def jobs_between(self, start, end):
        """Print history for the «السجل» tab, newest first."""
        with self.lock:
            return [dict(r) for r in self.db.execute(
                "SELECT * FROM jobs WHERE created>=? AND created<? ORDER BY created DESC LIMIT 5000", (start, end))]

    # ---------- folder watching (Telegram Desktop / WhatsApp Desktop) ----------
    def watch_once(self, pending):
        """One scan of the watched folders. `pending` maps path -> last seen size (stability check)."""
        s = self._settings
        for src in ("telegram", "whatsapp"):
            folder = Path(s[f"{src}_folder"])
            if not s[f"{src}_watch"] or not folder.is_dir():
                continue
            since = s.get(f"{src}_since", 0)
            try:
                entries = list(os.scandir(folder))
            except OSError:
                continue
            for e in entries:
                ext = os.path.splitext(e.name)[1].lower()
                if not e.is_file() or ext in TEMP_EXT or ext not in SUPPORTED or e.name.startswith("~$"):
                    continue
                st = e.stat()
                # 1 s slack: Windows file times tick coarser than time.time(), a file saved right after
                # watching was switched on can carry a slightly earlier timestamp
                if st.st_mtime < since - 1 or st.st_size == 0:
                    continue
                with self.lock:
                    if self.db.execute("SELECT 1 FROM seen WHERE path=? AND mtime=?", (e.path, st.st_mtime)).fetchone():
                        continue
                # import only once the size stopped changing (download finished)
                if pending.get(e.path) != st.st_size:
                    pending[e.path] = st.st_size
                    continue
                pending.pop(e.path, None)
                with self.lock:
                    self.db.execute("INSERT OR REPLACE INTO seen(path,mtime) VALUES(?,?)", (e.path, st.st_mtime))
                    self.db.commit()
                try:
                    res = self.import_path(e.path, source=src)
                    if res["status"] == "dup":
                        self.emit("dup", name=res["name"], old=res["dup_of"]["name"], source=src)
                except AppError as err:
                    self.emit("error", code=err.code, name=e.name)
                except Exception as err:  # keep the watcher alive whatever one file does
                    self.emit("error", code="import_failed", name=f"{e.name}: {err}")

    # ---------- «فتح بـ CopyPro»: another process drops a request, the running app picks it up ----------
    def post_open(self, paths):
        """Queue files to open (an empty list just asks the running window to come to the front)."""
        from . import single
        single.post_open(self.inbox_dir, paths)

    def drain_inbox(self):
        opened, wake = [], False
        for msg in sorted(self.inbox_dir.glob("*.json")):
            try:
                paths = json.loads(msg.read_text("utf-8"))
            except (OSError, ValueError):
                paths = []
            msg.unlink(missing_ok=True)
            wake = True
            for p in paths:
                try:
                    r = self.import_path(p, source="manual")
                    row = r["file"] if r["status"] == "ok" else r["dup_of"]   # already here: just open it
                    opened.append(row)
                    self.emit("open", file=row)
                except AppError as err:
                    self.emit("error", code=err.code, name=Path(p).name)
                except Exception as err:
                    self.emit("error", code="import_failed", name=f"{Path(p).name}: {err}")
        if wake and self.on_open:
            self.on_open()
        return opened

    def start_watcher(self, interval=1.0):
        def loop():
            pending, last_clean = {}, 0
            while True:
                try:
                    self.drain_inbox()
                    self.watch_once(pending)
                    if time.time() - last_clean > 600:   # auto-clean check every 10 minutes
                        last_clean = time.time()
                        self.cleanup_old()
                except Exception as err:
                    self.emit("error", code="watch_failed", name=str(err))
                if self.wake_event is not None:   # a second launch sets it: open its files at once, not up to 1 s later
                    import win32event
                    win32event.WaitForSingleObject(self.wake_event, int(interval * 1000))
                else:
                    time.sleep(interval)
        threading.Thread(target=loop, daemon=True, name="watcher").start()
