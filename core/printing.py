"""Windows printers, print planning and the print-job runner (chunks, pause/resume, resume-from-sheet)."""
import re
import threading
import time
from pathlib import Path

from PIL import Image

from . import pdftools
from .pdftools import pymupdf   # lazy proxy: PyMuPDF loads on first print op, not at startup
from .errors import AppError

try:
    import win32gui
    import win32print
    from PIL import ImageWin
except ImportError:  # non-Windows: only the simulated printer works
    win32print = None

SIM = "__sim__"
# name -> (DMPAPER id, width pt, height pt, PJL name)
PAPERS = {"A4": (9, 595.28, 841.89, "A4"), "A3": (8, 841.89, 1190.55, "A3"), "A5": (11, 419.53, 595.28, "A5"),
          "Letter": (1, 612, 792, "LETTER"), "Legal": (5, 612, 1008, "LEGAL")}
STATUS_BITS = {0x1: "paused", 0x2: "error", 0x4: "deleting", 0x8: "paper_jam", 0x10: "paper_out",
               0x20: "manual_feed", 0x40: "paper_problem", 0x80: "offline", 0x200: "busy", 0x400: "printing",
               0x800: "output_bin_full", 0x1000: "not_available", 0x2000: "waiting", 0x4000: "processing",
               0x8000: "initializing", 0x10000: "warming_up", 0x20000: "toner_low", 0x40000: "no_toner",
               0x100000: "user_intervention", 0x400000: "door_open", 0x1000000: "power_save"}
PROBLEM = {"error", "paper_jam", "paper_out", "paper_problem", "offline", "no_toner", "user_intervention",
           "door_open", "not_available", "output_bin_full"}
BUSY = {"busy", "printing", "processing", "warming_up", "initializing"}
ATTR_NETWORK, ATTR_WORK_OFFLINE = 0x10, 0x400
JOB_ERR = 0x2 | 0x20 | 0x40 | 0x200 | 0x400   # error, offline, paperout, blocked, user intervention
JOB_PAUSE, JOB_RESUME, JOB_DELETE = 1, 2, 5
DC = {"papers": 2, "duplex": 7, "color": 32}
DM_FIELDS = 0x1 | 0x2 | 0x100 | 0x800 | 0x1000 | 0x8000   # orientation, papersize, copies, color, duplex, collate


# ---------------- printer list ----------------
def _flags(status, attributes):
    f = [name for bit, name in STATUS_BITS.items() if status & bit]
    if attributes & ATTR_WORK_OFFLINE and "offline" not in f:
        f.append("offline")
    return f


def _state(flags):
    if PROBLEM & set(flags):
        return "problem"
    if BUSY & set(flags):
        return "busy"
    return "ready"


def _conn(port, driver, attributes):
    p, d = (port or "").upper(), (driver or "").lower()
    if p in ("NUL:", "FILE:", "PORTPROMPT:", "XPSPORT:") or any(
            k in d for k in ("pdf", "xps", "onenote", "fax", "software printer")) or p.startswith("MICROSOFT."):
        return "virtual"
    if p.startswith("USB") or p.startswith("DOT4"):
        return "usb"
    if p.startswith(("WSD", "IP_", "TCP", "HTTP")) or attributes & ATTR_NETWORK or p.startswith("\\\\"):
        return "network"
    if p.startswith(("LPT", "COM")):
        return "parallel"
    return "other"


def suggest_engine(driver):
    d = (driver or "").upper()
    if "PCL" in d:
        return "pcl"
    if "POSTSCRIPT" in d or re.search(r"\bPS\b", d):
        return "ps"
    return None


def list_printers():
    out = []
    if win32print:
        try:
            default = win32print.GetDefaultPrinter()
        except Exception:
            default = None
        for p in win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS, None, 2):
            flags = _flags(p["Status"], p["Attributes"])
            out.append({"name": p["pPrinterName"], "port": p["pPortName"], "driver": p["pDriverName"],
                        "default": p["pPrinterName"] == default, "conn": _conn(p["pPortName"], p["pDriverName"], p["Attributes"]),
                        "flags": flags, "state": _state(flags), "jobs": p["cJobs"],
                        "suggest": suggest_engine(p["pDriverName"]), "sim": False})
    out.append({"name": SIM, "port": "outputs", "driver": "CopyPro", "default": False, "conn": "virtual",
                "flags": [], "state": "ready", "jobs": 0, "suggest": "pdf", "sim": True})
    return out


_caps_cache = {}
_ip_cache = {}


def _ip_from_port(port):
    """Standard TCP/IP ports are named after the printer's address: "192.168.1.5" or "IP_192.168.1.5"."""
    m = re.match(r"^(?:IP_)?(\d{1,3}(?:\.\d{1,3}){3})(?:_\d+)?$", port or "")
    return m.group(1) if m else None


def _ip_from_location(text):
    """A WSD printer's location is its web service URL, e.g. http://169.254.82.31:3910/ (IPv4 only)."""
    m = re.search(r"//(\d{1,3}(?:\.\d{1,3}){3})[:/]", text or "")
    return m.group(1) if m else None


def printer_ip(name):
    """IPv4 address of a WSD network printer, so fast jobs go straight to its port 9100. Through a WSD port a raw
    job is accepted and marked complete but never printed. None for USB / TCP-IP / unknown printers."""
    if name in _ip_cache:
        return _ip_cache[name]
    if not is_wsd(name):
        return None
    import subprocess
    q = name.replace("'", "''")
    cmd = (f"Get-PnpDevice -Class PrintQueue -EA 0 | Where-Object FriendlyName -eq '{q}' | "
           "Get-PnpDeviceProperty -KeyName DEVPKEY_Device_LocationInfo -EA 0 | ForEach-Object Data")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True,
                             timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (OSError, subprocess.SubprocessError):
        return None                     # lookup failed this time: try again on the next job, do not remember it
    ip = _ip_from_location(out)
    _ip_cache[name] = ip
    return ip


def is_wsd(name):
    return next((p["port"] for p in list_printers() if p["name"] == name), "").upper().startswith("WSD")


def send_9100(ip, data, timeout=20):
    """Raw job straight to the printer (HP JetDirect port). OSError when it cannot be reached (nothing printed);
    AppError("send_interrupted") when it broke off after the printer already got part of the job."""
    import socket
    with socket.create_connection((ip, 9100), timeout=timeout) as s:
        try:
            s.sendall(data)
            s.shutdown(socket.SHUT_WR)
        except OSError as e:
            raise AppError("send_interrupted", str(e))


def capabilities(name):
    if name == SIM:
        return {"duplex": True, "color": True, "papers": list(PAPERS)}
    if name in _caps_cache:
        return _caps_cache[name]
    port = next((p["port"] for p in list_printers() if p["name"] == name), None)
    if port is None:
        raise AppError("printer_not_found", name)
    try:
        duplex = win32print.DeviceCapabilities(name, port, DC["duplex"]) == 1
        color = win32print.DeviceCapabilities(name, port, DC["color"]) == 1
        ids = set(win32print.DeviceCapabilities(name, port, DC["papers"]) or [])
        papers = [k for k, v in PAPERS.items() if v[0] in ids]
    except Exception:
        duplex, color, papers = False, True, []   # driver gave nothing; do not block printing
    caps = {"duplex": duplex, "color": color, "papers": papers}
    _caps_cache[name] = caps
    return caps


def set_default(name):
    if name == SIM:
        raise AppError("printer_not_found")
    win32print.SetDefaultPrinter(name)


# ---------------- planning ----------------
def parse_range(text, n):
    """'1-3,5' -> [0,1,2,4]; order kept."""
    text = (text or "").replace(" ", "").replace("،", ",")
    if not text:
        raise AppError("bad_page_range")
    out = []
    for tok in text.split(","):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", tok)
        if not m:
            raise AppError("bad_page_range", tok)
        a, b = int(m[1]), int(m[2] or m[1])
        if a < 1 or b < 1 or a > n or b > n:
            raise AppError("page_out_of_range", tok)
        out += list(range(a - 1, b)) if a <= b else list(range(a - 1, b - 2, -1))
    return out


def plan_sheets(npages, duplex, copies, collate):
    """List of sheets; each sheet is a list of 1-2 indexes into the page list."""
    per = 2 if duplex else 1
    one = [list(range(i, min(i + per, npages))) for i in range(0, npages, per)]
    if collate:
        return [s for _ in range(copies) for s in one]
    return [s for s in one for _ in range(copies)]


def normalize(opts):
    o = dict(opts)
    o.setdefault("paper", "A4")
    o.setdefault("orientation", "auto")
    o.setdefault("color", False)
    o.setdefault("duplex", "none")
    o.setdefault("scale", "auto")
    o.setdefault("range", "all")
    o.setdefault("separator", False)
    o.setdefault("collate", True)
    o["scale"] = str(o["scale"])   # "auto" | "fit" | "actual" | a percentage of fit-to-page, "25".."400"
    pct_ok = o["scale"].isdigit() and 25 <= int(o["scale"]) <= 400
    if o["paper"] not in PAPERS or o["orientation"] not in ("auto", "portrait", "landscape") \
            or o["duplex"] not in ("none", "long", "short") or not (o["scale"] in ("auto", "fit", "actual") or pct_ok):
        raise AppError("bad_choice")
    try:
        o["copies"] = int(o.get("copies", 1))
    except (TypeError, ValueError):
        raise AppError("bad_copies")
    if not 1 <= o["copies"] <= 999:
        raise AppError("bad_copies")
    if not o.get("files"):
        raise AppError("file_not_found")
    return o


def entries_for(store, o):
    """Page list for the job: (path, page_no) or None for a blank page."""
    duplex = o["duplex"] != "none"
    entries = []
    for n, fid in enumerate(o["files"]):
        f = store.get_file(fid)
        count = f["pages"]
        if len(o["files"]) == 1 and o["range"] == "custom":
            pages = parse_range(o.get("range_text", ""), count)
        elif len(o["files"]) == 1 and o["range"] == "list":
            pages = [int(p) for p in o.get("pages_list") or []]
            if not pages:
                raise AppError("no_pages_selected")
            if any(not 0 <= p < count for p in pages):
                raise AppError("page_out_of_range")
        else:
            pages = range(count)
        if n > 0:
            if duplex and len(entries) % 2:
                entries.append(None)          # every file starts on its own sheet
            if o["separator"]:
                entries += [None] * (2 if duplex else 1)
        entries += [(f["path"], p) for p in pages]
    return entries


def summary(store, opts):
    o = normalize(opts)
    entries = entries_for(store, o)
    sheets = plan_sheets(len(entries), o["duplex"] != "none", o["copies"], o["collate"])
    faces = sum(1 for s in sheets for i in s if entries[i] is not None)
    two_sided = sum(1 for s in sheets if len(s) == 2 and all(entries[i] is not None for i in s))
    return {"pages": len(entries), "sheets": len(sheets), "faces": faces, "two_sided": two_sided,
            "one_sided": len(sheets) - two_sided, "color": bool(o["color"]), "duplex": o["duplex"] != "none",
            "copies": o["copies"]}


def fit_rect(sw, sh, aw, ah, mode):
    """Place an sw x sh page in an aw x ah area. Returns (x, y, w, h), centered."""
    if mode == "actual" or (mode == "auto" and sw <= aw * 1.001 and sh <= ah * 1.001):
        s = 1.0
    elif str(mode).isdigit():          # 90 = a bit smaller than the sheet (no cut edges), 110 = a bit bigger
        s = min(aw / sw, ah / sh) * int(mode) / 100
    else:
        s = min(aw / sw, ah / sh)
    w, h = sw * s, sh * s
    return (aw - w) / 2, (ah - h) / 2, w, h


def pjl_wrap(data, lang, paper, duplex, color):
    head = ["\x1b%-12345X@PJL JOB NAME=\"CopyPro\"", f"@PJL SET PAPER={PAPERS[paper][3]}",
            "@PJL SET DUPLEX=" + ("OFF" if duplex == "none" else "ON")]
    if duplex != "none":
        head.append("@PJL SET BINDING=" + ("LONGEDGE" if duplex == "long" else "SHORTEDGE"))
    head += ["@PJL SET RENDERMODE=" + ("COLOR" if color else "GRAYSCALE"), f"@PJL ENTER LANGUAGE={lang}", ""]
    return "\r\n".join(head).encode("ascii") + data + b"\x1b%-12345X@PJL EOJ\r\n\x1b%-12345X"


def write_raster(doc, path, kind, options):
    """PCL or PostScript through MuPDF's document writer."""
    from pymupdf import mupdf as m
    pt = m.FzDocumentWriter.PathType_PCL if kind == "pcl" else m.FzDocumentWriter.PathType_PS
    w = m.FzDocumentWriter(str(path), options, pt)
    for page in doc:
        dev = m.fz_begin_page(w, m.fz_bound_page(page.this))
        m.fz_run_page(page.this, dev, m.FzMatrix(), m.FzCookie())
        m.fz_end_page(w)
    m.fz_close_document_writer(w)


# ---------------- job runner ----------------
# MuPDF is not thread-safe and several printers now print at once: one job renders at a time, sending stays parallel
RENDER = threading.RLock()


class Job:
    _ids = 0

    def __init__(self, mgr, o, entries, name, record=True):
        Job._ids += 1
        self.id, self.mgr, self.o, self.entries, self.name = Job._ids, mgr, o, entries, name
        self.printer = o["printer"]
        self.duplex = o["duplex"] != "none"
        self.sheets = plan_sheets(len(entries), self.duplex, o["copies"], o["collate"])
        self.total = len(self.sheets)
        self.faces = sum(1 for s in self.sheets for i in s if entries[i] is not None)
        st = mgr.store.settings()
        self.chunk = max(1, int(st["chunk"]))
        self.max_dpi = int(st["max_dpi"])
        # fast engines only on a printer whose test page passed (saved per printer); everything else uses the
        # Windows driver. The old single "engine" setting sent PDF to every printer and some printed nothing.
        self.engine = o.get("engine") or ("pdf" if self.printer == SIM else (st.get("engines") or {}).get(self.printer) or "gdi")
        self.used_engine, self.note = None, None
        self.state, self.error = "queued", None
        self.next = self.done = 0
        self.part = 0
        self.paused = self.cancelled = False
        self.restart_to = None
        self.spool = None            # current Windows spooler job id
        self.started = self.sending_since = None
        self.outputs = []
        self.docs, self.pdfs = {}, {}
        W, H = PAPERS[o["paper"]][1:3]
        first = next((e for e in entries if e), None)
        if o["orientation"] == "landscape" or (o["orientation"] == "auto" and first and self._wh(first)[0] > self._wh(first)[1]):
            W, H = H, W
        self.landscape = W > H
        self.paper_wh = (W, H)
        self.rid = mgr.store.record_job(name, printer_label(self.printer), self.total, self.faces,
                                        o["color"], self.duplex) if record else None
        self.thread = None
        self.group = None            # [order name, position, count] when printed as part of several files
        self.pending = False         # waiting its turn in a multi-file order

    # ----- helpers -----
    def _doc(self, path):
        if path not in self.docs:
            self.docs[path] = pdftools.open_doc(path)
        return self.docs[path]

    def _pdf(self, path):
        if path not in self.pdfs:
            self.pdfs[path] = pdftools.as_pdf(path)
        return self.pdfs[path]

    def _wh(self, e):
        r = self._doc(e[0])[e[1]].rect
        return r.width, r.height

    def _rot(self, w, h):
        # auto orientation: turn pages whose shape does not match the sheet
        return self.o["orientation"] == "auto" and (w > h) != self.landscape and abs(w - h) > 1

    def _faces(self, part):
        faces = []
        for k, sheet in enumerate(part):
            faces += [self.entries[i] for i in sheet]
            if self.duplex and len(sheet) == 1 and k < len(part) - 1:
                faces.append(None)    # blank back so the next sheet starts on a front side
        return faces

    def _compose(self, faces):
        with RENDER:
            return self._compose_locked(faces)

    def _compose_locked(self, faces):
        out = pymupdf.open()
        W, H = self.paper_wh
        for e in faces:
            page = out.new_page(width=W, height=H)
            if e is None:
                continue
            src = self._pdf(e[0])
            w, h = src[e[1]].rect.width, src[e[1]].rect.height
            rot = self._rot(w, h)
            if rot:
                w, h = h, w
            x, y, fw, fh = fit_rect(w, h, W, H, self.o["scale"])
            page.show_pdf_page(pymupdf.Rect(x, y, x + fw, y + fh), src, e[1], rotate=90 if rot else 0)
        return out

    # ----- engines -----
    def _send_sim(self, faces):
        doc = self._compose(faces)
        if not self.o["color"]:
            gray = pymupdf.open()
            for p in doc:   # show what B&W output will look like
                pix = p.get_pixmap(dpi=110, colorspace=pymupdf.csGRAY)
                gray.new_page(width=p.rect.width, height=p.rect.height).insert_image(p.rect, pixmap=pix)
            doc = gray
        safe = re.sub(r'[\\/:*?"<>|]', "_", self.name)[:60]
        out = self.mgr.store.out_dir / f"{time.strftime('%Y%m%d-%H%M%S')} {safe} - {self.part}.pdf"
        doc.save(out)
        self.outputs.append(str(out))
        return None

    def _send_raw(self, faces, kind):
        doc = self._compose(faces)
        if kind == "pdf":
            body, lang = doc.tobytes(garbage=3, deflate=True), "PDF"
        else:
            tmp = self.mgr.store.tmp_dir / f"job{self.id}.{kind}"
            dpi = min(self.max_dpi, 600)
            opts = f"resolution={dpi}" + (",colorspace=mono" if kind == "pcl" else "")
            write_raster(doc, tmp, kind, opts)
            body, lang = tmp.read_bytes(), ("PCL" if kind == "pcl" else "POSTSCRIPT")
            tmp.unlink(missing_ok=True)
        data = pjl_wrap(body, lang, self.o["paper"], self.o["duplex"], self.o["color"])
        ip = printer_ip(self.printer)
        if ip:                                   # WSD printer: skip the spooler, it would swallow the raw job
            send_9100(ip, data)
            return None
        if is_wsd(self.printer):                 # WSD without an IPv4 address (e.g. IPv6 only): raw would vanish
            raise AppError("no_direct_address", self.printer)
        h = win32print.OpenPrinter(self.printer)
        try:
            jid = win32print.StartDocPrinter(h, 1, (self.name, None, "RAW"))
            win32print.StartPagePrinter(h)
            win32print.WritePrinter(h, data)
            win32print.EndPagePrinter(h)
            win32print.EndDocPrinter(h)
        finally:
            win32print.ClosePrinter(h)
        return jid

    def _devmode(self):
        h = win32print.OpenPrinter(self.printer)
        try:
            dm = win32print.GetPrinter(h, 2)["pDevMode"]
        finally:
            win32print.ClosePrinter(h)
        if dm is None:
            return None
        dm.PaperSize = PAPERS[self.o["paper"]][0]
        dm.Orientation = 2 if self.landscape else 1
        dm.Color = 2 if self.o["color"] else 1
        dm.Duplex = {"none": 1, "long": 2, "short": 3}[self.o["duplex"]]
        dm.Copies, dm.Collate = 1, 0       # copies are laid out by CopyPro so a jam can resume per sheet
        dm.Fields = dm.Fields | DM_FIELDS
        return dm

    def _send_gdi(self, faces):
        gc = win32print.GetDeviceCaps
        hdc = win32gui.CreateDC("WINSPOOL", self.printer, self._devmode())
        started = False
        try:
            dpi = gc(hdc, 88)
            hw, hh, pw, ph, ox, oy = (gc(hdc, i) for i in (8, 10, 110, 111, 112, 113))
            jid = win32print.StartDoc(hdc, (self.name, None, None, 0))
            started = True
            for e in faces:
                win32print.StartPage(hdc)
                if e is not None:
                    self._draw(hdc, e, dpi, hw, hh, pw, ph, ox, oy)
                win32print.EndPage(hdc)
            win32print.EndDoc(hdc)
            return jid
        except Exception:
            if started:
                win32print.AbortDoc(hdc)
            raise
        finally:
            win32gui.DeleteDC(hdc)

    def _draw(self, hdc, e, dpi, hw, hh, pw, ph, ox, oy):
        with RENDER:
            self._draw_locked(hdc, e, dpi, hw, hh, pw, ph, ox, oy)

    def _draw_locked(self, hdc, e, dpi, hw, hh, pw, ph, ox, oy):
        page = self._doc(e[0])[e[1]]
        w, h = page.rect.width, page.rect.height
        rot = self._rot(w, h)
        if rot:
            w, h = h, w
        sw, sh = w * dpi / 72, h * dpi / 72
        _, _, fw, fh = fit_rect(sw, sh, hw, hh, self.o["scale"])
        # center on the physical sheet, then keep inside the printable area
        x = (pw - fw) / 2 - ox
        y = (ph - fh) / 2 - oy
        x = min(max(x, 0), hw - fw) if fw <= hw else (hw - fw) / 2
        y = min(max(y, 0), hh - fh) if fh <= hh else (hh - fh) / 2
        z = (fw / sw) * min(dpi, self.max_dpi) / 72
        mat = pymupdf.Matrix(z, z).prerotate(90 if rot else 0)
        mono = not self.o["color"]
        pix = page.get_pixmap(matrix=mat, alpha=False, colorspace=pymupdf.csGRAY if mono else pymupdf.csRGB)
        img = Image.frombytes("L" if mono else "RGB", (pix.width, pix.height), pix.samples)
        ImageWin.Dib(img).draw(hdc, (int(x), int(y), int(x + fw), int(y + fh)))

    def _send(self, part):
        faces = self._faces(part)
        if self.printer == SIM:
            self.used_engine = "sim"
            return self._send_sim(faces)
        engine = self.engine
        if engine == "pcl" and self.o["color"]:
            engine = "gdi"                      # PCL path is the fast black & white one
        if engine in ("pcl", "ps", "pdf"):
            try:
                jid = self._send_raw(faces, engine)
                self.used_engine = engine
                return jid
            except AppError as e:
                if e.code == "send_interrupted":
                    raise          # part already reached the printer: stop instead of printing it twice
                self.note = "fast_engine_failed"
            except Exception:
                self.note = "fast_engine_failed"
        self.used_engine = "gdi"
        return self._send_gdi(faces)

    # ----- spooler control -----
    def _job_ctl(self, cmd):
        if self.spool is None or self.printer == SIM:
            return
        try:
            h = win32print.OpenPrinter(self.printer)
            try:
                win32print.SetJob(h, self.spool, 0, None, cmd)
            finally:
                win32print.ClosePrinter(h)
        except Exception:
            pass   # job already left the queue

    def _wait(self, part_len):
        """Follow the spooler job until it leaves the queue. Returns False if interrupted."""
        if self.spool is None:
            self.done = self.next + part_len
            return True
        per = 2 if self.duplex else 1
        last_change, last_seen = time.time(), None
        h = win32print.OpenPrinter(self.printer)
        try:
            while True:
                if self.cancelled or self.restart_to is not None:
                    return False
                try:
                    info = win32print.GetJob(h, self.spool, 1)
                except Exception:
                    break                      # job finished and left the queue
                st = info["Status"]
                if st & (0x80 | 0x1000):       # printed / complete
                    break
                printed = info.get("PagesPrinted", 0) or 0
                self.done = self.next + min(part_len, printed // per)
                if (st, printed) != last_seen:
                    last_seen, last_change = (st, printed), time.time()
                if self.paused:
                    self.state = "paused"
                elif st & JOB_ERR:
                    self.state = "attention"
                else:
                    self.state = "printing" if printed or st & 0x10 else "in_queue"
                if time.time() - last_change > 900:
                    self.note = "timeout"
                    break
                time.sleep(0.7)
        finally:
            win32print.ClosePrinter(h)
        self.done = self.next + part_len
        return True

    def run(self):
        self.started = self.started or time.time()
        try:
            while self.next < self.total and not self.cancelled:
                if self.restart_to is not None:
                    self.next, self.done, self.restart_to = self.restart_to, self.restart_to, None
                if self.paused:
                    self.state = "paused"
                    time.sleep(0.3)
                    continue
                part = self.sheets[self.next:self.next + self.chunk]
                self.part += 1
                self.state = "sending"
                self.spool = self._send(part)
                self.state = "in_queue" if self.spool is not None else "printing"
                if self._wait(len(part)):
                    self.next += len(part)
                self.spool = None
            self.state = "cancelled" if self.cancelled else "completed"
        except AppError as e:
            self.state, self.error = "error", e.code
        except Exception as e:
            self.state, self.error = "error", str(e)
        finally:
            for d in list(self.docs.values()) + list(self.pdfs.values()):
                d.close()
            self.docs, self.pdfs = {}, {}
            if self.rid:
                self.mgr.store.set_job_status(self.rid, self.state)
                if self.state == "completed":
                    self.mgr.store.mark_printed(self.o.get("files") or [])   # an ID sheet's job carries [0]: no file to mark
                    self.mgr.delete_later(self.o.get("files") or [])

    def start(self):
        self.thread = threading.Thread(target=self.run, daemon=True, name=f"job{self.id}")
        self.thread.start()

    def info(self):
        elapsed = (time.time() - self.started) / 60 if self.started else 0
        rate = self.done / elapsed if elapsed > 0.05 and self.done else 0
        left = (self.total - self.done) / rate * 60 if rate else None
        return {"id": self.id, "name": self.name, "printer": self.printer, "state": self.state, "error": self.error,
                "total": self.total, "done": self.done, "faces": self.faces, "rate": round(rate, 1),
                "left": None if left is None else int(left), "part": self.part,
                "parts": -(-self.total // self.chunk), "engine": self.used_engine, "note": self.note,
                "outputs": self.outputs, "color": self.o["color"], "duplex": self.duplex, "group": self.group}


def printer_label(name):
    return "محاكاة (PDF)" if name == SIM else name


class PrintManager:
    AUTO_DELETE_SEC = 60   # «حذف المطبوع تلقائياً»: how long a printed file stays (time to reprint or save it)

    def __init__(self, store):
        self.store = store
        self.jobs = {}

    def delete_later(self, ids):
        ids = [i for i in ids if i]
        if ids and self.store.settings().get("auto_delete_printed"):
            t = threading.Timer(self.AUTO_DELETE_SEC, self._auto_delete, (ids,))
            t.daemon = True
            t.start()

    def _auto_delete(self, ids):
        if not self.store.settings().get("auto_delete_printed"):
            return
        live = {f for j in list(self.jobs.values()) if j.state not in ("completed", "error", "cancelled")
                for f in j.o.get("files") or []}
        busy = [i for i in ids if i in live]   # printing again right now: wait another round
        gone = [i for i in ids if i not in live]
        if gone and self.store.delete_files(gone):
            self.store.emit("deleted", ids=gone)
        if busy:
            self.delete_later(busy)

    def submit(self, opts, entries=None, name=None, record=True):
        job, warn = self._make(opts, entries, name, record)
        job.start()
        return {"job": job.info(), "warnings": warn}

    def submit_batch(self, items, group=None):
        """Several files, each its own job. Jobs for one printer print one after another, different printers
        work at the same time (a failed file does not stop the rest)."""
        if not items:
            raise AppError("file_not_found")
        made = [self._make(o) for o in items]      # validate everything before anything prints
        group = group or made[0][0].name
        for i, (job, _) in enumerate(made, 1):
            job.group, job.pending = [group, i, len(made)], True

        def run_all(queue):
            for job in queue:
                job.pending = False
                job.thread = threading.current_thread()
                job.run()
        queues = {}
        for job, _ in made:
            queues.setdefault(job.printer, []).append(job)
        for queue in queues.values():
            threading.Thread(target=run_all, args=(queue,), daemon=True, name="batch").start()
        return {"jobs": [j.info() for j, _ in made], "warnings": sorted({w for _, ws in made for w in ws})}

    def _make(self, opts, entries=None, name=None, record=True):
        o = normalize(opts) if entries is None else {**opts, **normalize({**opts, "files": [0]})}
        printers = {p["name"]: p for p in list_printers()}
        if o.get("printer") not in printers:
            raise AppError("printer_not_found", o.get("printer"))
        caps = capabilities(o["printer"])
        if o["duplex"] != "none" and not caps["duplex"]:
            raise AppError("duplex_not_supported")
        if caps["papers"] and o["paper"] not in caps["papers"]:
            raise AppError("paper_not_supported")
        warn = []
        if o["color"] and not caps["color"]:
            o["color"] = False
            warn.append("printer_is_mono")
        if "offline" in printers[o["printer"]]["flags"]:
            warn.append("printer_offline")
        if entries is None:
            entries = entries_for(self.store, o)
            names = [self.store.get_file(f)["name"] for f in o["files"]]
            name = names[0] if len(names) == 1 else f"{names[0]} +{len(names) - 1}"
        if not entries:
            raise AppError("no_pages_selected")
        job = Job(self, o, entries, name, record)
        self.jobs[job.id] = job
        return job, warn

    def preview(self, opts):
        """One copy laid out exactly like the print (same paper, turning, fitting), saved as tmp/preview.pdf."""
        o = normalize({**opts, "copies": 1})
        entries = entries_for(self.store, o)
        if not entries:
            raise AppError("no_pages_selected")
        job = Job(self, o, entries, "preview", record=False)   # not listed in self.jobs: never prints
        try:
            doc = job._compose(job._faces(job.sheets))
            doc.save(self.store.tmp_dir / "preview.pdf")
            faces = len(doc)
            doc.close()
        finally:
            for d in list(job.docs.values()) + list(job.pdfs.values()):
                d.close()
        return {"faces": faces, "sheets": job.total, "duplex": job.duplex, "color": bool(o["color"])}

    def test_page(self, printer, engine=None):
        out = self.store.tmp_dir / "test-page.pdf"
        pdftools.test_page(out, "CopyPro", [f"Printer: {printer_label(printer)}", f"Engine: {engine or 'default'}",
                                            time.strftime("%Y-%m-%d %H:%M")])
        opts = {"printer": printer, "engine": engine, "copies": 1, "scale": "actual"}
        return self.submit(opts, entries=[(str(out), 0)], name="Test page", record=False)

    def list(self):
        return [j.info() for j in sorted(self.jobs.values(), key=lambda j: -j.id)[:30]]

    def action(self, jid, act, sheet=None):
        job = self.jobs.get(int(jid))
        if not job:
            raise AppError("job_not_found")
        if act == "pause":
            job.paused = True
            job._job_ctl(JOB_PAUSE)
        elif act == "resume":
            job.paused = False
            job._job_ctl(JOB_RESUME)
        elif act == "cancel":
            job.cancelled = True
            job._job_ctl(JOB_DELETE)
            if job.state in ("queued", "paused"):
                job.state = "cancelled"
        elif act == "reprint":
            if any(e and not Path(e[0]).exists() for e in job.entries):
                raise AppError("file_not_found")
            new = Job(self, job.o, job.entries, job.name, record=job.rid is not None)
            new.group = job.group
            self.jobs[new.id] = new
            new.start()
            return new.info()
        elif act == "restart":
            k = int(sheet) - 1
            if not 0 <= k < job.total:
                raise AppError("page_out_of_range")
            if any(e and not Path(e[0]).exists() for e in job.entries):
                raise AppError("file_auto_deleted")
            job._job_ctl(JOB_DELETE)
            job.paused = job.cancelled = False
            if job.pending:                    # its turn in the order has not come yet
                job.next = job.done = k
                job.state = "queued"
            elif job.thread and job.thread.is_alive() and job.state not in ("completed", "error", "cancelled"):
                job.restart_to = k
            else:
                job.next = job.done = k
                job.error = job.note = None
                job.state = "queued"
                job.start()
        else:
            raise AppError("bad_choice", act)
        return job.info()
