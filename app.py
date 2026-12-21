"""CopyPro – copy-shop desktop app. Run: pythonw app.py   (add --hidden to start in the tray)."""
import base64
import ctypes
import io
import functools
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time
import traceback
import winreg
from pathlib import Path

from core import single

if __name__ == "__main__" and not single.claim():
    # CopyPro is already running: hand over the files (or just «show yourself») and leave
    # before the heavy imports below (pywebview, PyMuPDF), which cost about a second.
    single.post_open(single.HOME / "inbox", [a for a in sys.argv[1:] if not a.startswith("--")])
    sys.exit(0)

import webview

from core import mobile, pdftools, printing
from core.errors import AppError
from core.store import SUPPORTED, Store, unique_path

VERSION = "2.20.0"   # the same number as AppVersion in installer/CopyPro.iss (build.ps1 refuses a mismatch)
ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
HOME = single.HOME
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def api_call(fn):
    """Every API result is {"ok": true, "data": ...} or {"ok": false, "error": code}."""
    @functools.wraps(fn)
    def wrap(*a, **kw):
        try:
            return {"ok": True, "data": fn(*a, **kw)}
        except AppError as e:
            return {"ok": False, "error": e.code, "detail": e.detail}
        except Exception as e:
            traceback.print_exc()
            return {"ok": False, "error": "internal", "detail": str(e)}
    return wrap


def launch_command(*args):
    if getattr(sys, "frozen", False):
        base = f'"{sys.executable}"'
    else:
        pyw = Path(sys.executable).with_name("pythonw.exe")
        base = f'"{pyw if pyw.exists() else sys.executable}" "{Path(__file__).resolve()}"'
    return " ".join([base, *args])


def startup_command():
    return launch_command("--hidden")


OPEN_KEY = r"Software\Classes\SystemFileAssociations\{}\shell\CopyPro"


def set_open_with(on):
    """«فتح بـ CopyPro» in the right-click menu of every supported file type (current user only, no admin)."""
    icon = sys.executable if getattr(sys, "frozen", False) else str(ROOT / "web" / "icon.ico")
    for ext in sorted(SUPPORTED):
        key = OPEN_KEY.format(ext)
        if on:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as k:
                winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "فتح بـ CopyPro")
                winreg.SetValueEx(k, "Icon", 0, winreg.REG_SZ, icon)
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key + r"\command") as k:
                winreg.SetValueEx(k, "", 0, winreg.REG_SZ, launch_command('"%1"'))
        else:
            for sub in (key + r"\command", key):
                try:
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
                except FileNotFoundError:
                    pass


def set_startup(on):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, "CopyPro", 0, winreg.REG_SZ, startup_command())
        else:
            try:
                winreg.DeleteValue(k, "CopyPro")
            except FileNotFoundError:
                pass


class Api:
    def __init__(self, store, printer):
        self._store, self._print = store, printer
        self._window = None
        self._mobile = None

    # ----- app -----
    @api_call
    def init(self):
        real = [p for p in printing.list_printers() if not p["sim"] and p["conn"] != "virtual"]
        return {"settings": self._store.settings(), "version": VERSION, "home": str(HOME),
                "no_printers": not real, "office": pdftools.office_available()}

    @api_call
    def save_settings(self, changes):
        current = self._store.settings()
        for src in ("telegram", "whatsapp"):
            folder = changes.get(f"{src}_folder", current[f"{src}_folder"])
            if changes.get(f"{src}_watch") and not Path(folder).is_dir():
                raise AppError("folder_not_found", folder)
        if "startup" in changes:
            set_startup(bool(changes["startup"]))
        if "open_with" in changes:
            set_open_with(bool(changes["open_with"]))
        if changes.get("mobile") and not current.get("mobile_pin"):
            changes["mobile_pin"] = mobile.new_pin()
        if changes.get("drop") and not current.get("drop_secret"):
            changes["drop_secret"] = secrets.token_hex(16)
        saved = self._store.update_settings(changes)
        if self._mobile and ("mobile" in changes or "drop" in changes):
            try:
                self._mobile.sync()
            except OSError as e:
                self._store.update_settings({k: False for k in ("mobile", "drop") if k in changes})
                raise AppError("port_in_use", str(e))
        return saved

    # ----- phone companion (core/mobile.py) -----
    @api_call
    def update_check(self):
        """A newer CopyPro published on GitHub, or None (see core/update.py)."""
        from core import update
        self._update = update.latest(self._store.settings()["update_repo"], VERSION)
        return self._update

    @api_call
    def update_install(self):
        """Download the release found by update_check, check its SHA-256, run it silently and close CopyPro;
        the installer starts CopyPro again when it is done."""
        from core import update
        info = getattr(self, "_update", None)
        if not info:
            raise AppError("update_none")
        path = update.download(info, self._store.tmp_dir / "update")
        if not getattr(sys, "frozen", False):
            return {"installed": False, "path": str(path)}   # running from source: never replace the installed app
        update.install(path, sys.executable)
        threading.Timer(1.0, self._tray.quit).start()
        return {"installed": True}

    @api_call
    def mobile_info(self):
        return self._mobile.info()

    @api_call
    def mobile_new_pin(self):
        self._store.update_settings({"mobile_pin": mobile.new_pin()})
        return self._mobile.info()

    @api_call
    def m_init(self):
        s = self._store.settings()
        real = [p for p in printing.list_printers() if not p["sim"] and p["conn"] != "virtual"]
        return {"version": VERSION, "prices": s["prices"], "simulate": s["simulate"], "no_printers": not real}

    @api_call
    def m_upload(self, name, b64):
        try:
            return self._store.import_bytes(str(name), base64.b64decode(b64), source="mobile")
        except AppError as e:
            return {"status": "error", "error": e.code, "name": name}

    # ----- customers send files by QR («استقبال من الموبايل») -----
    def drop_upload(self, name, customer, b64):
        """Called by core/mobile.py for the customer page (not reachable through the staff PIN API)."""
        try:
            r = self._store.import_bytes(name, base64.b64decode(b64), source="mobile", sender=customer or "زبون")
            if r["status"] == "dup":   # the customer sent it again: still chime and open the copy we already have
                self._store.emit("imported", file={**r["dup_of"], "sender": customer or r["dup_of"].get("sender")}, source="mobile")
            return {"ok": True, "status": r["status"]}
        except AppError as e:
            return {"ok": False, "error": e.code}
        except ValueError:
            return {"ok": False, "error": "invalid_file"}

    @staticmethod
    def _drop_image(b64):
        """A customer photo (base64) as an upright RGB PIL image, or None if unreadable."""
        from PIL import Image, ImageOps
        try:
            im = Image.open(io.BytesIO(base64.b64decode(b64)))
            return ImageOps.exif_transpose(im).convert("RGB")
        except Exception:
            return None

    def drop_detect(self, b64, corners=None):
        """Customer crop page: find the document's 4 corners (or snap the dragged ones onto the real edges).
        Called by core/mobile.py only — read-only, saves nothing. Corners are in full-image pixels."""
        from core import idcards
        img = self._drop_image(b64)
        if img is None:
            return {"ok": False, "error": "invalid_image"}
        if corners is None:
            found, sure = idcards.detect(img)
            res = {"corners": found or idcards.default_corners(img), "sure": bool(sure), "found": found is not None}
        else:
            if len(corners) != 4:
                return {"ok": False, "error": "bad_value"}
            res = {"corners": idcards.refine(img, corners), "sure": False, "found": True}
        res.update({"ok": True, "src": self._jpeg_url(img, 1100), "w": img.width, "h": img.height})
        return res

    def drop_crop(self, name, customer, b64, corners, kind="unified", enhance="light"):
        """Customer crop page: straighten the document at the 4 corners, clean it up, and send it to the shop.
        Called by core/mobile.py only. kind picks the true size (id_sizes); enhance is the clean-up mode."""
        from core import idcards
        img = self._drop_image(b64)
        if img is None:
            return {"ok": False, "error": "invalid_image"}
        if not isinstance(corners, list) or len(corners) != 4:
            return {"ok": False, "error": "bad_value"}
        sizes = self._store.settings()["id_sizes"]
        if kind not in sizes:
            kind = "unified"
        if enhance not in idcards.ENHANCE:
            enhance = "light"
        try:
            w, h, _ = sizes[kind]
            card = idcards.enhance(idcards.warp(img, [[float(x), float(y)] for x, y in corners], w, h), enhance)
            buf = io.BytesIO()
            card.save(buf, "PNG", compress_level=3)
        except Exception:
            return {"ok": False, "error": "invalid_image"}
        base = (str(name).rsplit(".", 1)[0] or "مستمسك")[:100]
        try:
            r = self._store.import_bytes(base + ".png", buf.getvalue(), source="mobile", sender=customer or "زبون")
            if r["status"] == "dup":
                self._store.emit("imported", file={**r["dup_of"], "sender": customer or r["dup_of"].get("sender")}, source="mobile")
            return {"ok": True, "status": r["status"]}
        except AppError as e:
            return {"ok": False, "error": e.code}
        except ValueError:
            return {"ok": False, "error": "invalid_file"}

    @api_call
    def drop_info(self):
        info = self._mobile.drop_info()
        info["qr"], info["qr_error"] = None, None
        if info["urls"]:
            try:
                info["qr"] = "data:image/png;base64," + base64.b64encode(mobile.qr_png(info["urls"][0])).decode()
            except AppError as e:
                info["qr_error"] = e.code   # the link still works without the picture
        return info

    @api_call
    def drop_new_link(self):
        self._store.update_settings({"drop_secret": secrets.token_hex(16)})
        return self._mobile.drop_info()

    @api_call
    def drop_poster(self):
        """A4 sheet to hang in the shop: big QR + how-to. Added to the files so it prints from the print center."""
        info = self._mobile.drop_info()
        if not info["urls"]:
            raise AppError("drop_off")
        out = self._store.new_output_path("QR - إرسال الملفات.pdf")
        pdftools.qr_poster(out, mobile.qr_png(info["urls"][0], scale=20), info["name_url"], info["daily"], ROOT / "web" / "fonts")
        return self._store.add_output(out)

    @api_call
    def poll(self, since):
        return self._store.poll(int(since))

    @api_call
    def stats(self):
        return self._store.stats()

    @api_call
    def report(self, start, end):
        return self._store.jobs_between(float(start), float(end))

    @api_call
    def open_folder(self, which):
        folder = {"home": HOME, "outputs": self._store.out_dir, "files": self._store.files_dir}.get(which)
        if folder is None:
            folder = Path(which)
            if not folder.is_dir():
                raise AppError("folder_not_found")
        os.startfile(folder)

    @api_call
    def open_file(self, path):
        p = Path(path).resolve()
        if not p.is_file() or not p.is_relative_to(HOME.resolve()):
            raise AppError("file_not_found")
        os.startfile(p)

    @api_call
    def pick_folder(self, start=""):
        res = self._window.create_file_dialog(webview.FileDialog.FOLDER, directory=start or "")
        return res[0] if res else None

    @api_call
    def save_as(self, ids):
        """Copy files out of the workspace: one file -> «Save as» dialog, several -> pick a folder.
        Returns the folder they went to (None when the dialog was cancelled)."""
        files = [self._store.get_file(int(i)) for i in ids]
        if not files:
            raise AppError("file_not_found")
        named = lambda f: Path(f["name"]).stem + Path(f["path"]).suffix   # Office files are kept as PDF
        if len(files) == 1:
            res = self._window.create_file_dialog(webview.FileDialog.SAVE, save_filename=named(files[0]))
            dest = res[0] if isinstance(res, (list, tuple)) else res
            if not dest:
                return None
            shutil.copy2(files[0]["path"], dest)
            return str(Path(dest).parent)
        res = self._window.create_file_dialog(webview.FileDialog.FOLDER)
        if not res:
            return None
        folder = Path(res[0])
        for f in files:
            shutil.copy2(f["path"], unique_path(folder, named(f)))
        return str(folder)

    @api_call
    def copy_text(self, text):
        subprocess.run("clip", input=str(text).encode("utf-16-le"), check=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    # ----- files -----
    @api_call
    def files(self):
        return self._store.list_files()

    def _import_many(self, paths, force=False, source="manual"):
        out = []
        for p in paths:
            try:
                r = self._store.import_path(p, source=source, force=force)
                r["src"] = str(p)
                out.append(r)
            except AppError as e:
                out.append({"status": "error", "error": e.code, "name": Path(p).name})
        return out

    @api_call
    def import_dialog(self):
        types = ("Supported (*.pdf;*.jpg;*.jpeg;*.png;*.bmp;*.tif;*.tiff;*.webp;*.gif;*.heic;*.heif;*.doc;*.docx;*.rtf;*.odt;*.txt;"
                 "*.xls;*.xlsx;*.ods;*.csv;*.ppt;*.pptx;*.pps;*.ppsx;*.odp)", "All files (*.*)")
        paths = self._window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True, file_types=types)
        return self._import_many(paths or [])

    @api_call
    def id_import_dialog(self):
        """«استيراد صور» on the IDs tab: pictures only, no duplicate check (the same card is often shot again),
        and the photos stay on the IDs tab instead of the Inbox."""
        types = ("Images (*.jpg;*.jpeg;*.png;*.bmp;*.tif;*.tiff;*.webp;*.heic;*.heif)", "All files (*.*)")
        paths = self._window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True, file_types=types)
        out = self._import_many(paths or [], force=True)
        self._store.set_area([r["file"]["id"] for r in out if r.get("status") == "ok" and r["file"]["kind"] == "image"], "ids")
        return out

    @api_call
    def import_path(self, path, source="manual"):
        return self._import_many([path], force=True, source=source)[0]

    @api_call
    def import_data(self, name, b64, force=False):
        try:
            r = self._store.import_bytes(name, base64.b64decode(b64), force=bool(force))
        except AppError as e:
            return {"status": "error", "error": e.code, "name": name}
        return r

    @api_call
    def rename(self, fid, name):
        return self._store.rename_file(int(fid), name)

    @api_call
    def set_area(self, ids, area=None):
        return self._store.set_area([int(i) for i in ids], area)

    @api_call
    def delete_files(self, ids):
        return self._store.delete_files([int(i) for i in ids])

    @api_call
    def delete_all(self):
        return self._store.delete_all()

    @api_call
    def import_log(self):
        return self._store.import_log()

    @api_call
    def clear_log(self):
        self._store.clear_log()

    # ----- viewer + tools -----
    @api_call
    def file_info(self, fid):
        f = self._store.get_file(int(fid))
        return {**f, "sizes": pdftools.page_sizes(f["path"]), "undo": self._store.undo_count(f["id"])}

    @api_call
    def page_img(self, fid, index, width=260):
        f = self._store.get_file(int(fid))
        jpg = pdftools.page_png(f["path"], int(index), int(width), "jpeg")
        return "data:image/jpeg;base64," + base64.b64encode(jpg).decode()

    @api_call
    def clean_preview(self, fid, index, mode, opts=None):
        f = self._store.get_file(int(fid))
        before, after, info = pdftools.clean_preview(f["path"], int(index), mode, 700, opts)
        url = lambda b: "data:image/jpeg;base64," + base64.b64encode(b).decode()
        return {"before": url(before), "after": url(after), **info}

    @api_call
    def clean_pages(self, fid, pages, mode, opts=None):
        f = self._store.clean_pages(int(fid), pages or [], mode, opts)
        return {**f, "undo": self._store.undo_count(f["id"])}

    @api_call
    def stack(self, fid):
        info, f = self._store.stack_pages(int(fid))
        return {**info, "file": {**f, "undo": self._store.undo_count(f["id"])}}

    @api_call
    def compress(self, fid, level):
        f = self._store.get_file(int(fid))
        out = self._store.new_output_path(Path(f["name"]).stem + " - مضغوط.pdf")
        res = pdftools.compress(f["path"], out, level)
        if res["changed"]:
            res["file"] = self._store.add_output(out)
        return res

    @api_call
    def images_to_pdf(self, ids):
        files = [self._store.get_file(int(i)) for i in ids]
        imgs = [f for f in files if f["kind"] == "image"]
        if not imgs:
            raise AppError("need_images")
        out = self._store.new_output_path(Path(imgs[0]["name"]).stem + (" +%d" % (len(imgs) - 1) if len(imgs) > 1 else "") + ".pdf")
        pdftools.images_to_pdf([f["path"] for f in imgs], out)
        return self._store.add_output(out)

    # ----- ID cards on A4 («الهويات») -----
    def _ids_dir(self):
        d = self._store.tmp_dir / "ids"     # customers' ID photos: emptied at every start (main)
        d.mkdir(parents=True, exist_ok=True)
        return d

    @staticmethod
    def _jpeg_url(im, side):
        from PIL import Image
        k = side / max(im.size)
        if k < 1:   # reducing_gap: shrink by whole steps first, far faster than a full-quality resize of 12 MP
            im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.Resampling.BICUBIC, reducing_gap=2)
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

    @api_call
    def id_card(self, fid, kind, corners=None, flip=False, enhance="light", tone=None, trim=0):
        """Cut one side of a card out of an imported photo. corners=None: find them; else the user's 4 corners.
        flip: how far the side is turned clockwise, 0/90/180/270 (True = 180, the older form).
        tone: [brightness, contrast, colour] in % (100 = as is); trim: mm shaved off each edge."""
        from core import idcards   # OpenCV is heavy: loaded on first use, not at startup
        turn = 180 if flip is True else int(flip or 0) % 360
        if turn not in idcards.TURNS:
            raise AppError("bad_value", "turn")
        sizes = self._store.settings()["id_sizes"]
        if kind not in sizes or enhance not in idcards.ENHANCE:
            raise AppError("bad_choice", str(kind))
        f = self._store.get_file(int(fid))
        if not f or f["kind"] != "image":
            raise AppError("need_images")
        img = idcards.load_image(f["path"])
        first = corners is None
        if first:   # auto=False: a rough guess or nothing found, the owner checks the corners
            corners, auto = idcards.detect(img)
        else:
            corners, auto = idcards.order_corners(corners), False
        found = corners is not None
        if not found:
            corners = idcards.default_corners(img)
        w, h, _ = sizes[kind]
        tone = list(tone or idcards.TONE)
        raw = idcards.warp(img, corners, w, h)
        face = idcards.face_score(raw) if first else None   # which side has the holder's photo (front/back order)
        issues = idcards.quality(img, corners if found else None, raw, w)   # judged on the photo, before any touch-up
        card = idcards.tune(idcards.enhance(raw, enhance), tone, trim)
        if turn:
            card = card.rotate(-turn, expand=True)   # PIL turns counter-clockwise; 90/270 make it upright
        key = abs(hash((str(corners), w, h, str(tone), float(trim))))
        out = self._ids_dir() / f"{int(fid)}-{kind}-{turn}-{enhance}-{key}.png"
        card.save(out, compress_level=1)   # a working file read back once for the PDF: speed over size
        k = 900 / max(img.size)
        return {"fid": int(fid), "kind": kind, "turn": turn, "flip": turn == 180, "enhance": enhance, "tone": tone,
                "trim": float(trim), "path": str(out),
                "corners": corners, "auto": auto, "issues": issues, "src": self._jpeg_url(img, 900),
                "src_scale": min(1.0, k), "thumb": self._jpeg_url(card, 400), "face": face}

    @api_call
    def id_corners(self, fid, corners=None):
        """For the crop editor. corners=None: find the card again; else snap the owner's corners onto its real edges."""
        from core import idcards
        f = self._store.get_file(int(fid))
        if not f or f["kind"] != "image":
            raise AppError("need_images")
        img = idcards.load_image(f["path"])
        if corners is None:
            found, sure = idcards.detect(img)
            return {"corners": found or idcards.default_corners(img), "sure": sure, "found": found is not None}
        if len(corners) != 4:
            raise AppError("bad_value", "corners")
        return {"corners": idcards.refine(img, corners), "sure": False, "found": True}

    @api_call
    def id_layout(self, cards, split=False):
        from core import idcards
        s = self._store.settings()
        return idcards.layout(cards, s["id_sizes"], s["id_spacing"], s["id_front"], bool(split))

    @api_call
    def id_jpg(self, pages, images, gray=False):
        """The sheets as JPG pictures (300 dpi, one per sheet) for a customer who wants them on the phone."""
        import pymupdf
        tmp = self._ids_dir() / "sheets.pdf"
        self._id_build(pages, images, gray, tmp)
        out = []
        try:
            with pymupdf.open(str(tmp)) as doc:
                for page in doc:
                    path = self._store.new_output_path("هويات.jpg")
                    pix = page.get_pixmap(dpi=300, colorspace=pymupdf.csGRAY if gray else pymupdf.csRGB)
                    pix.save(str(path), jpg_quality=92)
                    out.append(self._store.add_output(path))
        finally:
            tmp.unlink(missing_ok=True)
        return out

    @api_call
    def id_pdf(self, pages, images, gray=False):
        out = self._store.new_output_path("هويات.pdf")
        self._id_build(pages, images, gray, out)
        return self._store.add_output(out)

    def _id_build(self, pages, images, gray, out):
        from core import idcards
        root = self._ids_dir().resolve()
        imgs = {}
        for card, sides in images.items():
            for side, p in sides.items():
                if p and Path(p).resolve().parent != root:   # only cards this tab made, never an arbitrary path
                    raise AppError("bad_choice", side)
            imgs[int(card)] = sides
        idcards.build_pdf(pages, imgs, out, cut_lines=self._store.settings()["id_cut_lines"], gray=bool(gray))

    # ----- printing -----
    @api_call
    def printers(self):
        return printing.list_printers()

    @api_call
    def printer_caps(self, name):
        return printing.capabilities(name)

    @api_call
    def set_default_printer(self, name):
        printing.set_default(name)

    @api_call
    def test_page(self, name, engine=None):
        return self._print.test_page(name, engine)

    @api_call
    def summary(self, opts):
        return printing.summary(self._store, opts)

    @api_call
    def preview(self, opts):
        return self._print.preview(opts)

    @api_call
    def preview_img(self, index, width=260):
        jpg = pdftools.page_png(self._store.tmp_dir / "preview.pdf", int(index), int(width), "jpeg")
        return "data:image/jpeg;base64," + base64.b64encode(jpg).decode()

    @api_call
    def print(self, opts):
        return self._print.submit(opts)

    @api_call
    def page_op(self, fid, op, pages=None, angle=0, order=None):
        f = self._store.page_op(int(fid), op, pages or [], angle, order)
        return {**f, "undo": self._store.undo_count(f["id"])}

    @api_call
    def page_undo(self, fid):
        f = self._store.page_undo(int(fid))
        return {**f, "undo": self._store.undo_count(f["id"])}

    @api_call
    def merge(self, ids):
        files = [self._store.get_file(int(i)) for i in ids]
        if len(files) < 2:
            raise AppError("need_two_files")
        out = self._store.new_output_path(Path(files[0]["name"]).stem + f" + {len(files) - 1} - مدمج.pdf")
        pdftools.merge([f["path"] for f in files], out)
        return self._store.add_output(out)

    @api_call
    def print_batch(self, items, group=None):
        return self._print.submit_batch(items, group)

    @api_call
    def jobs(self):
        return self._print.list()

    @api_call
    def job_action(self, jid, act, sheet=None):
        return self._print.action(jid, act, sheet)


class Tray:
    """Icon next to the clock: closing the window hides it, receiving keeps running."""

    def __init__(self, window):
        self.window, self.icon, self.quitting = window, None, False

    def start(self):
        import pystray
        from PIL import Image
        img = Image.open(ROOT / "web" / "icon.png")
        menu = pystray.Menu(pystray.MenuItem("فتح CopyPro", self.show, default=True),
                            pystray.MenuItem("خروج", self.quit))
        self.icon = pystray.Icon("CopyPro", img, "CopyPro", menu)
        self.icon.run_detached()

    def show(self, *_):
        self.window.show()
        self.window.restore()

    def quit(self, *_):
        self.quitting = True
        if self.icon:
            self.icon.stop()
        self.window.destroy()


def clear_stale_web_cache():
    """After an update the window kept showing the old app.js from WebView2's HTTP cache. When the bundled page
    files change, drop that cache (settings and local storage stay)."""
    web = ROOT / "web"
    build = "|".join(f"{n}:{(web / n).stat().st_mtime_ns}:{(web / n).stat().st_size}" for n in ("index.html", "app.js", "app.css"))
    stamp = HOME / "webview" / "page-build.txt"
    try:
        if stamp.read_text("utf-8") == build:
            return
    except OSError:
        pass
    for sub in ("Cache", "Code Cache"):
        shutil.rmtree(HOME / "webview" / "EBWebView" / "Default" / sub, ignore_errors=True)
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(build, "utf-8")


def main():
    hidden = "--hidden" in sys.argv
    files = [a for a in sys.argv[1:] if not a.startswith("--")]   # from «فتح بـ CopyPro»
    store = Store(HOME)          # the single-instance check already ran at the top of this file
    # tmp holds only working files (ID photos, edit copies, the print preview, update downloads): a crash or a failed
    # edit left them behind (332 MB seen), so the whole folder starts empty on every start
    shutil.rmtree(store.tmp_dir, ignore_errors=True)
    store.tmp_dir.mkdir(parents=True, exist_ok=True)
    store.wake_event = single.wake_event()
    if files:
        store.post_open(files)
        hidden = False
    if store.settings()["open_with"]:
        try:
            set_open_with(True)   # refreshes the menu entry if the exe was moved
        except OSError:
            traceback.print_exc()
    store.start_watcher()
    api = Api(store, printing.PrintManager(store))
    api._mobile = mobile.MobileServer(api, ROOT / "web", store)
    try:
        api._mobile.sync()
    except OSError:
        traceback.print_exc()   # port taken: the settings panel shows it as off
    clear_stale_web_cache()
    window = webview.create_window("CopyPro", str(ROOT / "web" / "index.html"), js_api=api,
                                   width=1320, height=860, min_size=(1040, 680), hidden=hidden, maximized=True,
                                   background_color="#0f1420")
    api._window = window
    tray = Tray(window)
    api._tray = tray   # an update closes CopyPro the normal way before the installer runs
    store.on_open = tray.show

    def on_closing():
        if store.settings()["tray"] and not tray.quitting:
            threading.Thread(target=window.hide, daemon=True).start()
            return False   # cancel the close; the app keeps receiving files
        if tray.icon:
            tray.icon.stop()
        return True

    window.events.closing += on_closing

    def warm_up():   # OpenCV takes ~1-3 s to load: done quietly once the window is up, so «الهويات» answers at once
        # lowest thread priority: on a 4-core shop PC it must never slow the first clicks
        ctypes.windll.kernel32.SetThreadPriority(ctypes.windll.kernel32.GetCurrentThread(), -2)
        time.sleep(8)
        try:
            from core import idcards
            idcards.warm()
        except Exception:
            traceback.print_exc()
    threading.Thread(target=warm_up, daemon=True).start()
    webview.start(tray.start, gui="edgechromium", debug="--debug" in sys.argv, private_mode=False,
                  storage_path=str(HOME / "webview"))


if __name__ == "__main__":
    main()
