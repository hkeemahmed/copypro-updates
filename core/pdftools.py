"""PDF / image helpers: open, render, stack, compress, images->PDF, Office->PDF, test page."""
import io
import os
import shutil
import subprocess
import tempfile
import threading
import time
import winreg
from collections import OrderedDict
from pathlib import Path

from PIL import Image, ImageFilter, ImageMath, ImageOps, ImageSequence

from .errors import AppError


# PyMuPDF costs ~2.7 s to import, but the app window needs nothing from it until
# the first thumbnail, import or print. This proxy defers that load off startup:
# every `pymupdf.X` here imports the real module on first attribute access.
class _LazyPyMuPDF:
    _mod = None
    def __getattr__(self, name):
        if _LazyPyMuPDF._mod is None:
            import pymupdf as _real
            _LazyPyMuPDF._mod = _real
        return getattr(_LazyPyMuPDF._mod, name)
pymupdf = _LazyPyMuPDF()

MM = 72 / 25.4
A4 = (595.28, 841.89)
IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp", ".gif"}
WORD_EXT = {".doc", ".docx", ".docm", ".dot", ".dotx", ".rtf", ".odt", ".txt"}
EXCEL_EXT = {".xls", ".xlsx", ".xlsm", ".ods", ".csv"}
PPT_EXT = {".ppt", ".pptx", ".pps", ".ppsx", ".odp"}


def _image_bytes(path):
    """Image as PNG/JPEG bytes with EXIF rotation applied, or None if MuPDF can read it as is."""
    with Image.open(path) as im:
        rotated = im.getexif().get(0x0112, 1) != 1
        if not rotated and im.format in ("JPEG", "PNG", "BMP", "TIFF", "GIF"):
            return None
        im = ImageOps.exif_transpose(im)
        buf = io.BytesIO()
        if im.mode in ("RGBA", "LA", "P"):
            im.convert("RGBA").save(buf, "PNG")
        else:
            im.convert("RGB").save(buf, "JPEG", quality=95)
        return buf.getvalue()


def heic_to_jpeg(src, dest):
    """iPhone HEIC/HEIF photo -> JPEG with its rotation applied. Needs the pillow-heif package."""
    try:
        from pillow_heif import register_heif_opener
    except ImportError:
        raise AppError("unsupported_type", Path(src).name)
    register_heif_opener()
    try:
        with Image.open(src) as im:
            ImageOps.exif_transpose(im).convert("RGB").save(dest, "JPEG", quality=95)
    except Exception:
        Path(dest).unlink(missing_ok=True)
        raise AppError("invalid_image", Path(src).name)


def open_doc(path):
    path = str(path)
    ext = Path(path).suffix.lower()
    try:
        if ext in IMG_EXT:
            data = _image_bytes(path)
            if data is not None:
                return pymupdf.open(stream=data)
        return pymupdf.open(path)
    except Exception:
        pass
    # raised outside the except block: the MuPDF traceback would keep the file locked on Windows
    raise AppError("invalid_image" if ext in IMG_EXT else "invalid_pdf")


def inspect(path):
    doc = open_doc(path)
    with doc:
        if doc.needs_pass:
            raise AppError("encrypted_pdf")
        if doc.page_count == 0:
            raise AppError("invalid_pdf")
        return ("pdf" if doc.is_pdf else "image"), doc.page_count


def as_pdf(path):
    doc = open_doc(path)
    if doc.is_pdf:
        return doc
    return pymupdf.open("pdf", doc.convert_to_pdf())


_CACHE, _CACHE_LOCK, _CACHE_SIZE = OrderedDict(), threading.Lock(), 4
_CACHE_BYTES = 150 * 1024 * 1024   # whole files are held in memory: cap the total, the newest one always stays


def _viewed_doc(path):
    """Documents kept open for repeated renders (thumbnails, viewer, preview). Opened from bytes in memory, so the
    file itself is never held open and Windows can still replace or delete it. Call with _CACHE_LOCK held."""
    p = Path(path)
    st = p.stat()
    key = (str(p), st.st_mtime_ns, st.st_size)
    doc = _CACHE.get(key)
    if doc is not None:
        _CACHE.move_to_end(key)
        return doc
    for old in [k for k in _CACHE if k[0] == key[0]]:     # an older version of the same file
        _CACHE.pop(old).close()
    data = None
    try:
        if p.suffix.lower() in IMG_EXT:
            data = _image_bytes(p)
        doc = pymupdf.open(stream=data or p.read_bytes())
    except Exception:
        doc = None
    if doc is None:   # raised outside the except block, like open_doc
        raise AppError("invalid_image" if p.suffix.lower() in IMG_EXT else "invalid_pdf")
    _CACHE[key] = doc
    while len(_CACHE) > 1 and (len(_CACHE) > _CACHE_SIZE or sum(k[2] for k in _CACHE) > _CACHE_BYTES):
        _CACHE.popitem(last=False)[1].close()
    return doc


def page_sizes(path):
    with _CACHE_LOCK:
        return [[round(p.rect.width, 1), round(p.rect.height, 1)] for p in _viewed_doc(path)]


def page_png(path, index, width, fmt="png"):
    """One page as PNG (or JPEG: much smaller for thumbnails, so it crosses to the window faster)."""
    with _CACHE_LOCK:
        doc = _viewed_doc(path)
        if not 0 <= index < doc.page_count:
            raise AppError("page_out_of_range")
        page = doc[index]
        z = max(0.05, min(width / page.rect.width, 4))
        pix = page.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
        return pix.tobytes("jpeg", jpg_quality=82) if fmt == "jpeg" else pix.tobytes("png")


CLEAN_DPI = 200


def _clean_image(img, mode, lo=60, hi=215):
    """Fix a dark page photo/scan. whiten: paper white, text black (grey/yellow paper, dark scans);
    shadow: only even out the light (hand/phone shadow); invert: white text on black -> black on white."""
    import cv2   # here, not at the top: OpenCV costs start-up time and only cleaning needs it
    import numpy as np
    img = img.convert("RGB")
    if mode == "invert":
        return ImageOps.invert(img)
    w, h = img.size
    a = np.asarray(img)
    # the paper's own colour everywhere: shrink, drop the (dark) text with a max filter, blur, grow back
    small = cv2.resize(a, (max(1, w // 8), max(1, h // 8)), interpolation=cv2.INTER_LINEAR)
    small = cv2.GaussianBlur(cv2.dilate(small, np.ones((5, 5), np.uint8)), (0, 0), 4)
    paper = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    # each colour / the paper's same colour: paper becomes white (shadow and yellow/grey tint go), ink colours stay
    out = cv2.divide(a, cv2.add(paper, 1), scale=255)
    if mode == "whiten":   # stronger: light grey -> white, faint text -> darker (lo/hi: the «القوة» slider)
        lut = np.clip((np.arange(256) - lo) * 255 // (hi - lo), 0, 255).astype(np.uint8)
        out = cv2.LUT(out, lut)
    return Image.fromarray(out)


def _page_image(page, dpi):
    pix = page.get_pixmap(dpi=dpi, alpha=False, colorspace=pymupdf.csRGB)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def _page_opts(opts, i):
    """The options for page i: its own dragged corners first, then the corners shared by all pages."""
    o = dict(opts or {})
    o["quad"] = (o.get("quads") or {}).get(str(i)) or o.get("quad")
    return o


def clean_preview(path, index, mode, width=700, opts=None):
    """(before, after, info) of one page for the before/after view: JPEG bytes and docclean.process's info."""
    from . import docclean   # OpenCV: loaded on first use, not at start
    with _CACHE_LOCK:
        doc = _viewed_doc(path)
        if not 0 <= index < doc.page_count:
            raise AppError("page_out_of_range")
        page = doc[index]
        before = _page_image(page, max(30, int(width / page.rect.width * 72)))
    after, info = docclean.process(before, mode, _page_opts(opts, index), before.width / (page.rect.width / MM))
    jpg = lambda im: (lambda b: (im.save(b, "JPEG", quality=85), b.getvalue())[1])(io.BytesIO())
    return jpg(before), jpg(after), info


def clean_pages(path, out, pages, mode, opts=None):
    """Copy of the file with the chosen pages cleaned (as images); the other pages untouched. A page cut out or
    straightened keeps its width and takes the new shape's height; «A4» puts every cleaned page on A4."""
    from . import docclean
    if mode not in docclean.MODES:
        raise AppError("bad_choice", mode)
    fit = bool(docclean.options(opts)["fit"])
    src = as_pdf(path)
    sel = set(pages) if pages else set(range(src.page_count))
    if any(not 0 <= p < src.page_count for p in sel):
        raise AppError("page_out_of_range")
    from collections import deque
    from concurrent.futures import ThreadPoolExecutor
    dst = pymupdf.open()

    def work(i, img):   # runs on a worker thread: OpenCV lets go of the GIL, so pages are cleaned side by side
        img, info = docclean.process(img, mode, _page_opts(opts, i), CLEAN_DPI / 25.4)
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=88)
        return buf.getvalue(), img.size, info

    def place(i, fut):   # pages go into the new file in their order
        if fut is None:
            dst.insert_pdf(src, from_page=i, to_page=i)
            return
        data, (iw, ih), info = fut.result()
        w, h = src[i].rect.width, src[i].rect.height
        if fit:
            w, h = A4 if ih >= iw else A4[::-1]
        elif info["changed"]:
            h = w * ih / iw
        new = dst.new_page(width=w, height=h)
        # on A4: a 5 mm margin (printers cannot reach the edge), the picture centred at its own shape
        new.insert_image(new.rect + (5 * MM, 5 * MM, -5 * MM, -5 * MM) if fit else new.rect, stream=data)

    workers = max(1, min(8, os.cpu_count() or 2))
    with ThreadPoolExecutor(workers) as ex:
        todo = deque()
        for i, page in enumerate(src):   # MuPDF draws pages one at a time; only the cleaning runs in parallel
            todo.append((i, ex.submit(work, i, _page_image(page, CLEAN_DPI)) if i in sel else None))
            while len(todo) > 2 * workers:   # a few pages ahead, not the whole file in memory
                place(*todo.popleft())
        while todo:
            place(*todo.popleft())
    dst.save(out, garbage=3, deflate=True)
    return {"pages": len(sel)}


def stack_landscape(path, out):
    """Every two pages go one above the other on a portrait A4 sheet."""
    src = as_pdf(path)
    dst = pymupdf.open()
    W, H = A4
    m, half = 6 * MM, H / 2
    for i in range(0, src.page_count, 2):
        page = dst.new_page(width=W, height=H)
        for k, j in enumerate((i, i + 1)):
            if j < src.page_count:
                page.show_pdf_page(pymupdf.Rect(m, k * half + m, W - m, (k + 1) * half - m), src, j)
    dst.save(out, garbage=3, deflate=True)
    portrait = any(p.rect.height > p.rect.width for p in src)
    return {"portrait": portrait}


COMPRESS = {"light": (200, 85), "medium": (150, 70), "strong": (96, 50)}


def compress(path, out, level):
    if level not in COMPRESS:
        raise AppError("bad_choice", level)
    dpi, quality = COMPRESS[level]
    doc = as_pdf(path)
    doc.rewrite_images(dpi_threshold=dpi + 10, dpi_target=dpi, quality=quality)
    doc.save(out, garbage=4, deflate=True, clean=True)
    before, after = os.path.getsize(path), os.path.getsize(out)
    if after >= before * 0.98:
        Path(out).unlink(missing_ok=True)
        return {"before": before, "after": before, "changed": False}
    return {"before": before, "after": after, "changed": True}


def rebuild(path, out, order, rotate=None):
    """New PDF with pages in `order` (indexes may repeat); `rotate` maps a new-page index to extra degrees."""
    doc = as_pdf(path)
    doc.select(order)
    for i, deg in (rotate or {}).items():
        page = doc[i]
        page.set_rotation((page.rotation + deg) % 360)
    doc.save(out, garbage=3, deflate=True)


def merge(paths, out):
    dst = pymupdf.open()
    for p in paths:
        dst.insert_pdf(as_pdf(p))
    dst.save(out, garbage=3, deflate=True)


def images_to_pdf(paths, out, margin_mm=5):
    """Each image (each frame for multi-page TIFF/GIF) on its own A4 sheet, orientation by aspect."""
    dst = pymupdf.open()
    m = margin_mm * MM
    for p in paths:
        try:
            im = Image.open(p)
        except Exception:
            raise AppError("invalid_image", Path(p).name)
        with im:
            for frame in ImageSequence.Iterator(im):
                fr = ImageOps.exif_transpose(frame.copy())
                if fr.mode in ("RGBA", "LA", "P"):
                    bg = Image.new("RGB", fr.size, "white")
                    rgba = fr.convert("RGBA")
                    bg.paste(rgba, mask=rgba.getchannel("A"))
                    fr = bg
                fr = fr.convert("L" if fr.mode in ("1", "L") else "RGB")
                buf = io.BytesIO()
                fr.save(buf, "JPEG", quality=92)
                W, H = (A4[1], A4[0]) if fr.width > fr.height else A4
                page = dst.new_page(width=W, height=H)
                page.insert_image(pymupdf.Rect(m, m, W - m, H - m), stream=buf.getvalue(), keep_proportion=True)
    if dst.page_count == 0:
        raise AppError("need_images")
    dst.save(out, garbage=3, deflate=True)


def qr_poster(out, qr_png, url, daily, fonts_dir):
    """A4 sign for the shop wall: Arabic how-to (ZainPC, shaped by MuPDF's HTML engine) around a big QR."""
    doc = pymupdf.open()
    W, H = A4
    page = doc.new_page(width=W, height=H)
    css = ("@font-face {font-family: Z; src: url(ZainPC.ttf);} "
           "* {font-family: Z; text-align: center; direction: rtl; margin: 0; color: #17202b;}")
    arch = pymupdf.Archive(str(fonts_dir))
    page.insert_htmlbox(pymupdf.Rect(40, 60, W - 40, 200),
                        '<p style="font-size:44px; font-weight:bold">أرسل ملفاتك للطباعة</p>'
                        '<p style="font-size:22px; color:#14788c">امسح الرمز بكاميرا الموبايل</p>', css=css, archive=arch)
    size = 340
    page.insert_image(pymupdf.Rect((W - size) / 2, 215, (W + size) / 2, 215 + size), stream=qr_png)
    steps = ("<p style='font-size:20px'>١. افتح الكاميرا ووجّهها على الرمز</p>"
             "<p style='font-size:20px'>٢. اكتب اسمك واختر الملفات أو صوّر الأوراق</p>"
             "<p style='font-size:20px'>٣. ملفاتك توصل للمحل مباشرة ✓</p>"
             "<p style='font-size:15px; color:#667386'>لازم تكون على نفس شبكة الواي فاي في المحل</p>")
    if daily:
        steps += f"<p style='font-size:15px; color:#a86400'>هذا الرمز صالح ليوم {time.strftime('%Y-%m-%d')} فقط</p>"
    page.insert_htmlbox(pymupdf.Rect(40, 580, W - 40, 790), steps, css=css, archive=arch)
    page.insert_text((40, H - 30), url, fontsize=9, color=(0.4, 0.45, 0.53))
    doc.save(out)


def test_page(out, title="CopyPro test page", lines=()):
    doc = pymupdf.open()
    W, H = A4
    page = doc.new_page(width=W, height=H)
    page.insert_text((60, 90), title, fontsize=22)
    y = 130
    for ln in lines:
        page.insert_text((60, y), ln, fontsize=12)
        y += 20
    # 10 cm ruler: if it measures 10 cm on paper, scaling is right
    x0, ry = 60, y + 40
    page.draw_line((x0, ry), (x0 + 100 * MM, ry), width=1)
    for i in range(0, 101):
        tick = 12 if i % 10 == 0 else (8 if i % 5 == 0 else 4)
        page.draw_line((x0 + i * MM, ry), (x0 + i * MM, ry - tick), width=0.5)
        if i % 10 == 0:
            page.insert_text((x0 + i * MM - 3, ry + 14), str(i // 10), fontsize=9)
    page.insert_text((x0, ry + 34), "10 cm", fontsize=11)
    for k, gray in enumerate((0, 0.25, 0.5, 0.75)):
        page.draw_rect(pymupdf.Rect(60 + k * 60, ry + 60, 110 + k * 60, ry + 110), fill=(gray,) * 3, color=None)
    page.draw_rect(pymupdf.Rect(20, 20, W - 20, H - 20), width=0.5)
    doc.save(out)


# ---------------- Office -> PDF ----------------
def _has_progid(progid):
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, progid))
        return True
    except OSError:
        return False


def find_soffice():
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                 os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
        p = Path(base) / "LibreOffice" / "program" / "soffice.exe"
        if p.exists():
            return str(p)
    return shutil.which("soffice")


def office_available():
    if _has_progid("Word.Application"):
        return "Microsoft Office"
    if find_soffice():
        return "LibreOffice"
    return None


def _ms_office(src, dst, ext):
    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    try:
        if ext in WORD_EXT:
            app = win32com.client.DispatchEx("Word.Application")
            app.Visible, app.DisplayAlerts = False, 0
            try:
                d = app.Documents.Open(src, False, True, False)  # FileName, ConfirmConversions, ReadOnly, AddToRecent
                d.ExportAsFixedFormat(dst, 17)                   # wdExportFormatPDF
                d.Close(0)
            finally:
                app.Quit()
        elif ext in EXCEL_EXT:
            app = win32com.client.DispatchEx("Excel.Application")
            app.Visible, app.DisplayAlerts = False, False
            try:
                wb = app.Workbooks.Open(src, 0, True)
                wb.ExportAsFixedFormat(0, dst)                   # xlTypePDF
                wb.Close(False)
            finally:
                app.Quit()
        else:
            app = win32com.client.DispatchEx("PowerPoint.Application")
            try:
                pres = app.Presentations.Open(src, True, False, False)  # ReadOnly, Untitled, WithWindow
                pres.SaveAs(dst, 32)                                    # ppSaveAsPDF
                pres.Close()
            finally:
                app.Quit()
    finally:
        pythoncom.CoUninitialize()


def office_to_pdf(src, dst):
    src, dst = str(Path(src).resolve()), str(Path(dst).resolve())
    ext = Path(src).suffix.lower()
    tried = False
    if _has_progid("Word.Application"):
        tried = True
        try:
            _ms_office(src, dst, ext)
            if Path(dst).exists():
                return "Microsoft Office"
        except Exception:
            pass  # fall through to LibreOffice
    soffice = find_soffice()
    if soffice:
        tried = True
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", tmp, src],
                           timeout=180, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            result = Path(tmp) / (Path(src).stem + ".pdf")
            if result.exists():
                shutil.move(str(result), dst)
                return "LibreOffice"
    raise AppError("convert_failed" if tried else "office_not_available", Path(src).name)
