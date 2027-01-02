"""Core self-check. Uses only the simulated printer: nothing is sent to a real printer.
Run: python tests/test_core.py"""
import sys
import threading
import tempfile
import time
from pathlib import Path

import pymupdf
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import pdftools, printing  # noqa: E402
from core.errors import AppError  # noqa: E402
from core.store import Store  # noqa: E402


def make_pdf(path, n, landscape=False):
    d = pymupdf.open()
    for i in range(n):
        p = d.new_page(width=842 if landscape else 595, height=595 if landscape else 842)
        p.insert_text((72, 72), f"page {i + 1}")
    d.save(path)


def wait(mgr, jid, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        j = mgr.jobs[jid].info()
        if j["state"] in ("completed", "error", "cancelled"):
            return j
        time.sleep(0.05)
    raise AssertionError("job did not finish")


def expect_error(code, fn, *a, **kw):
    try:
        fn(*a, **kw)
    except AppError as e:
        assert e.code == code, (e.code, code)
        return
    raise AssertionError(f"expected {code}")


def test_cut_helpers():
    """Corners nudged off the sheet snap back to its edges; a missing model file is not an error."""
    import numpy as np
    import cv2
    from core import docclean
    true = [[300, 200], [1250, 320], [1150, 1000], [220, 880]]
    a = np.full((1200, 1600, 3), 60, np.uint8)
    cv2.fillPoly(a, [np.int32(true)], (235, 235, 235))
    off = [[x + dx, y + dy] for (x, y), (dx, dy) in zip(true, [(7, -6), (-6, -7), (-7, 6), (6, 7)])]
    r = docclean.refine(Image.fromarray(a), off)
    assert np.abs(np.float32(r) - docclean.order_corners(true)).max() <= 3, r
    saved, docclean.MODEL = docclean.MODEL, docclean.MODEL.with_name("missing.onnx")
    try:
        assert docclean.ai_mask(Image.fromarray(a)) is None and docclean.find_paper(Image.fromarray(a)) is not None
    finally:
        docclean.MODEL = saved


def test_heic(tmp):
    """iPhone photos come in as JPEG."""
    from pillow_heif import from_pillow
    st = Store(tmp / "heic")
    from_pillow(Image.new("RGB", (300, 200), (200, 50, 50))).save(tmp / "b.heic")
    f = st.import_path(tmp / "b.heic")["file"]
    assert f["name"].endswith(".jpg") and f["kind"] == "image", f


def test_docclean(src):
    """«تنظيف» options: the paper found in a table photo, a tilted scan levelled, «ذكي», holes, specks, A4."""
    import numpy as np
    import cv2
    from PIL import ImageDraw
    from core import docclean
    ppm = 200 / 25.4

    def text_page(w=1000, h=1414, bg=235):
        im = Image.new("RGB", (w, h), (bg, bg, bg - 10))
        d = ImageDraw.Draw(im)
        for y in range(150, h - 150, 45):
            d.rectangle([90, y, w - 90, y + 12], fill=(30, 30, 30))
        return im

    # a page photographed slanted on a dark wooden table: found, cut out, upright
    page = np.asarray(text_page())
    photo = np.full((1600, 1600, 3), (70, 45, 30), np.uint8)
    dst = np.float32([[330, 140], [1310, 210], [1260, 1500], [260, 1430]])
    m = cv2.getPerspectiveTransform(np.float32([[0, 0], [1000, 0], [1000, 1414], [0, 1414]]), dst)
    cv2.warpPerspective(page, m, (1600, 1600), photo, borderMode=cv2.BORDER_TRANSPARENT)
    q = docclean.find_paper(Image.fromarray(photo))
    assert q is not None and np.abs(np.float32(q) * 1600 - dst).max() < 25, q
    out, info = docclean.process(Image.fromarray(photo), "auto", {"crop": "auto"}, ppm)
    assert info["changed"] and info["mode"] == "whiten" and .6 < out.width / out.height < .8, (info, out.size)
    assert np.asarray(out.convert("L"))[30:-30, 30:-30].mean() > 150          # no table left inside
    # a flat scan (white page with a drawn box) is never cut down to the box
    scan = text_page(bg=250)
    ImageDraw.Draw(scan).rectangle([200, 300, 800, 900], outline=(0, 0, 0), width=6)
    assert docclean.find_paper(scan) is None

    # a scan tilted 3°: levelled
    tilted = docclean._rotate(np.asarray(text_page(bg=250)), -3)
    assert abs(docclean.skew_angle(tilted) - 3) <= .3, docclean.skew_angle(tilted)
    assert docclean.process(Image.fromarray(tilted), "whiten", {"deskew": True}, ppm)[1]["changed"]

    # «ذكي»: white text on black -> invert; a colour photo -> shadow (keeps its colours)
    black = Image.new("RGB", (400, 560), (15, 15, 15)); ImageDraw.Draw(black).rectangle([60, 100, 340, 120], fill=(240,) * 3)
    assert docclean.process(black, "auto")[1]["mode"] == "invert"
    colour = Image.new("RGB", (400, 560), (250, 250, 250)); ImageDraw.Draw(colour).rectangle([20, 40, 380, 400], fill=(200, 60, 40))
    assert docclean.process(colour, "auto")[1]["mode"] == "shadow"
    bluish = text_page(bg=250).convert("RGB")                                     # white paper under a blue phone cast
    bluish = Image.fromarray((np.asarray(bluish) * [.78, .86, 1.0]).astype(np.uint8))
    assert docclean.process(bluish, "auto")[1]["mode"] == "whiten"

    # punch holes and specks go, the text and an Arabic-sized dot stay; no colour when asked
    im = text_page(bg=250)
    d = ImageDraw.Draw(im)
    d.ellipse([20, 600, 20 + 6 * ppm, 600 + 6 * ppm], fill=(60, 60, 60))          # a 6 mm hole at the side
    d.point([(500, 128), (520, 131)], fill=(0, 0, 0))                              # single-pixel specks
    d.ellipse([500, 1320, 506, 1326], fill=(0, 0, 0))                              # a ~0.8 mm letter dot
    out = np.asarray(docclean.process(im, "whiten", {"holes": True, "despeckle": True, "keep_color": False}, ppm)[0])
    assert out[600 + 3 * round(ppm), 20 + 3 * round(ppm)].min() > 240, "hole painted white"
    assert out[128, 500].min() > 200 and out[1323, 503].max() < 100, "speck gone, letter dot kept"
    assert out[156, 500].max() < 100, "text kept"
    assert (out[..., 0] == out[..., 1]).all(), "black and white"
    for bad in ({"crop": "x"}, {"strength": 9}, {"quad": [[0, 0], [1, 0]]}):
        expect_error("bad_choice" if "crop" in bad else "bad_value", docclean.process, im, "whiten", bad)

    # on file: the photo's page cut out keeps its width; «A4» puts it on A4; per-page corners win
    Image.fromarray(photo).save(src / "table.jpg")
    out = src / "table-clean.pdf"
    pdftools.clean_pages(src / "table.jpg", out, [], "auto", {"crop": "auto"})
    r = pymupdf.open(out)[0].rect
    assert .6 < r.width / r.height < .8, r
    pdftools.clean_pages(src / "table.jpg", out, [], "auto", {"crop": "auto", "fit": True})
    r = pymupdf.open(out)[0].rect
    assert (round(r.width), round(r.height)) == (595, 842), r
    pdftools.clean_pages(src / "table.jpg", out, [], "whiten", {"crop": "auto", "quads": {"0": [[0, 0], [.5, 0], [.5, 1], [0, 1]]}})
    r = pymupdf.open(out)[0].rect
    assert abs(r.height / r.width - 2) < .05, r


def test_all():
    tmp = Path(tempfile.mkdtemp())
    st = Store(tmp / "home")
    assert st.settings()["auto_delete_printed"] is True   # on by default
    st.update_settings({"auto_delete_printed": False})    # the checks below print the same files many times
    src = tmp / "in"
    src.mkdir()

    # import + duplicate detection
    make_pdf(src / "a.pdf", 5, landscape=True)
    r = st.import_path(src / "a.pdf")
    assert r["status"] == "ok" and r["file"]["pages"] == 5
    assert r["file"]["orig"] == "a.pdf"   # the name as received (Word/PowerPoint keep their real type for the icon)
    assert st.import_path(src / "a.pdf")["status"] == "dup"
    assert st.import_path(src / "a.pdf", force=True)["status"] == "ok"
    Image.new("RGB", (400, 300), "red").save(src / "b.jpg")
    img = st.import_path(src / "b.jpg")["file"]
    assert img["kind"] == "image"
    assert img["area"] is None                           # new files go to «الوارد»
    st.set_area([img["id"]], "mobile")                   # moved to «الموبايل»
    assert st.get_file(img["id"])["area"] == "mobile"
    st.set_area([img["id"]], None)
    expect_error("bad_value", st.set_area, [img["id"]], "x")
    (src / "x.exe").write_bytes(b"x")
    expect_error("unsupported_type", st.import_path, src / "x.exe")
    (src / "bad.pdf").write_bytes(b"not a pdf")
    expect_error("invalid_pdf", st.import_path, src / "bad.pdf")
    assert [x["status"] for x in st.import_log()].count("dup") == 1

    # tools
    a = r["file"]
    out = st.new_output_path("stack.pdf")
    pdftools.stack_landscape(a["path"], out)
    assert pdftools.inspect(out) == ("pdf", 3)
    out2 = st.new_output_path("imgs.pdf")
    pdftools.images_to_pdf([img["path"]], out2)
    w, h = pdftools.page_sizes(out2)[0]
    assert w > h  # landscape image -> landscape sheet
    assert pdftools.page_png(a["path"], 0, 200)[:4] == b"\x89PNG"

    # planning
    assert printing.parse_range("1-3,5", 5) == [0, 1, 2, 4]
    for bad in ("", "0", "9", "a-b"):
        expect_error("bad_page_range" if bad in ("", "a-b") else "page_out_of_range", printing.parse_range, bad, 5)
    assert printing.plan_sheets(3, True, 2, True) == [[0, 1], [2], [0, 1], [2]]
    assert printing.plan_sheets(2, False, 2, False) == [[0], [0], [1], [1]]
    s = printing.summary(st, {"files": [a["id"], img["id"]], "duplex": "long", "separator": True, "copies": 2})
    # 5 pages + pad + 2 blank separators + 1 page = 9 entries -> 5 sheets per copy, 6 printed faces
    assert s["sheets"] == 10 and s["faces"] == 12, s
    assert printing.fit_rect(100, 100, 200, 200, "auto") == (50, 50, 100, 100)
    assert printing.fit_rect(400, 200, 200, 200, "auto")[2:] == (200, 100)
    assert printing.fit_rect(100, 100, 200, 200, "90") == (10, 10, 180, 180)      # % of fit-to-page, centred
    assert printing.normalize({"files": [1], "scale": 110})["scale"] == "110"
    expect_error("bad_choice", printing.normalize, {"files": [1], "scale": "500"})

    # watcher: only new, finished files
    watch = tmp / "tg"
    watch.mkdir()
    make_pdf(watch / "old.pdf", 1)
    time.sleep(1.3)   # older than the 1 s slack the watcher allows
    st.update_settings({"telegram_folder": str(watch), "telegram_watch": True})
    make_pdf(watch / "new.pdf", 2)
    (watch / "partial.pdf.part").write_bytes(b"x")
    pending = {}
    st.watch_once(pending)          # first sight: size recorded
    st.watch_once(pending)          # stable: imported
    st.watch_once(pending)          # already seen: nothing
    names = [f["name"] for f in st.list_files() if f["source"] == "telegram"]
    assert names == ["new.pdf"], names

    # printing on the simulated printer, with resume-from-sheet
    st.update_settings({"chunk": 2})
    mgr = printing.PrintManager(st)
    assert st.get_file(a["id"])["printed"] is None   # a new file is «جديد» until a job of it completes
    j = mgr.submit({"printer": printing.SIM, "files": [a["id"]], "copies": 1})["job"]
    j = wait(mgr, j["id"])
    assert j["state"] == "completed" and j["done"] == 5 and len(j["outputs"]) == 3, j
    for _ in range(100):   # marked in the job's finally, just after the state turns completed
        if st.get_file(a["id"])["printed"]:
            break
        time.sleep(0.02)
    assert st.get_file(a["id"])["printed"] > 0
    assert any(e["kind"] == "printed" and a["id"] in e["ids"] for e in st.poll(0)["events"])
    assert pdftools.inspect(j["outputs"][0])[1] == 2
    mgr.action(j["id"], "restart", 4)
    j2 = wait(mgr, j["id"])
    assert j2["state"] == "completed" and len(j2["outputs"]) == 4, j2
    t = wait(mgr, mgr.test_page(printing.SIM)["job"]["id"])
    assert t["state"] == "completed", t
    expect_error("bad_copies", mgr.submit, {"printer": printing.SIM, "files": [a["id"]], "copies": 0})
    expect_error("printer_not_found", mgr.submit, {"printer": "nope", "files": [a["id"]]})

    # engine per printer: own choice first, then the general one; SIM always "pdf"
    st.update_settings({"engine": "pdf", "engines": {"HP4": "pcl"}})   # old global "pdf" must not reach other printers
    o = printing.normalize({"printer": "HP4", "files": [a["id"]]})
    ent = printing.entries_for(st, o)
    assert printing.Job(mgr, o, ent, "t", record=False).engine == "pcl"
    assert printing.Job(mgr, {**o, "printer": "Brother"}, ent, "t", record=False).engine == "gdi"
    assert printing.Job(mgr, {**o, "printer": printing.SIM}, ent, "t", record=False).engine == "pdf"
    st.update_settings({"engines": {}})

    # fast jobs to WSD printers go straight to IP:9100
    assert printing._ip_from_port("IP_192.168.1.5") == "192.168.1.5" and printing._ip_from_port("192.168.1.5_1") == "192.168.1.5"
    assert printing._ip_from_port("USB003") is None and printing._ip_from_port("WSD-01fa3540") is None
    assert printing._ip_from_location("http://169.254.82.31:3910/") == "169.254.82.31"
    assert printing._ip_from_location("http://[fe80::3e52:82ff:fec6:f182%16]:3911/") is None
    import socket, threading as th
    srv = socket.socket(); srv.bind(("127.0.0.1", 0)); srv.listen(1); got = []
    def take():
        c, _ = srv.accept(); buf = b""
        while chunk := c.recv(65536):
            buf += chunk
        got.append(buf); c.close()
    t = th.Thread(target=take); t.start()
    orig = socket.create_connection   # point "port 9100" at the local test listener
    socket.create_connection = lambda addr, timeout=None: orig((addr[0], srv.getsockname()[1]), timeout)
    try:
        printing.send_9100("127.0.0.1", b"\x1b%-12345X@PJL" + b"x" * 200000)
    finally:
        socket.create_connection = orig
    t.join(5); srv.close()
    assert got and got[0].startswith(b"\x1b%-12345X@PJL") and len(got[0]) == 200013, len(got[0]) if got else None
    # WSD printer without an IPv4 address: the fast path refuses (the job then uses the driver), never the spooler
    printing._ip_cache["WSDv6"] = None
    real_wsd = printing.is_wsd
    printing.is_wsd = lambda n: n == "WSDv6"
    jw = printing.Job(mgr, {**o, "printer": "WSDv6", "engine": "pdf"}, ent, "t", record=False)
    try:
        expect_error("no_direct_address", jw._send_raw, jw._faces(jw.sheets), "pdf")
    finally:
        printing.is_wsd = real_wsd
        printing._ip_cache.pop("WSDv6", None)
        for d in list(jw.docs.values()) + list(jw.pdfs.values()):   # Job.run normally closes them
            d.close()

    # several files: separate jobs, one after another, each with its own settings
    b = mgr.submit_batch([{"printer": printing.SIM, "files": [a["id"]], "copies": 2},
                          {"printer": printing.SIM, "files": [img["id"]], "color": True}], "order")
    ids = [x["id"] for x in b["jobs"]]
    assert [x["group"] for x in b["jobs"]] == [["order", 1, 2], ["order", 2, 2]]
    first, second = wait(mgr, ids[0]), wait(mgr, ids[1])
    assert first["state"] == second["state"] == "completed" and first["total"] == 10 and second["color"], (first, second)
    assert Path(first["outputs"][-1]).stat().st_mtime <= Path(second["outputs"][0]).stat().st_mtime  # printed in order
    expect_error("bad_copies", mgr.submit_batch, [{"printer": printing.SIM, "files": [a["id"]], "copies": 0}])

    # shared between printers: different printers work at once, one printer keeps its own order
    real = printing.list_printers, printing.capabilities, printing.Job._send
    fake = lambda n: {"name": n, "flags": []}
    printing.list_printers = lambda: [fake("A"), fake("B")]
    printing.capabilities = lambda n: {"duplex": True, "color": True, "papers": []}
    together, log = threading.Barrier(2, timeout=10), []

    def send(job, part):
        if not any(p == job.printer for p, _ in log):
            together.wait()          # only passes if A and B are sending at the same moment
        log.append((job.printer, job.id))

    printing.Job._send = send
    try:
        s = mgr.submit_batch([{"printer": p, "files": [img["id"]]} for p in ("A", "B", "A")], "split")
        done = [wait(mgr, x["id"]) for x in s["jobs"]]
        assert [d["state"] for d in done] == ["completed"] * 3, done
        assert [j for p, j in log if p == "A"] == [s["jobs"][0]["id"], s["jobs"][2]["id"]], log
    finally:
        printing.list_printers, printing.capabilities, printing.Job._send = real

    # page editing + undo (a = 5 landscape pages)
    sizes0 = pdftools.page_sizes(a["path"])
    f = st.page_op(a["id"], "duplicate", [0])
    assert f["pages"] == 6
    f = st.page_op(f["id"], "delete", [1, 2])
    assert f["pages"] == 4
    f = st.page_op(f["id"], "rotate", [0], 90)
    w0, h0 = pdftools.page_sizes(f["path"])[0]
    assert h0 > w0                                  # landscape page now portrait
    f = st.page_op(f["id"], "move", order=[3, 2, 1, 0])
    assert pdftools.page_sizes(f["path"])[3] == [w0, h0]  # rotated page moved to the end
    expect_error("cannot_delete_all_pages", st.page_op, f["id"], "delete", [0, 1, 2, 3])
    expect_error("bad_value", st.page_op, f["id"], "move", order=[0, 0, 1, 2])
    for _ in range(4):
        f = st.page_undo(f["id"])
    assert f["pages"] == 5 and pdftools.page_sizes(f["path"]) == sizes0 and st.undo_count(f["id"]) == 0
    expect_error("nothing_to_undo", st.page_undo, f["id"])
    im = st.page_op(img["id"], "duplicate", [0])   # image becomes a 2-page PDF, undo brings the image back
    assert im["kind"] == "pdf" and im["pages"] == 2
    assert st.page_undo(img["id"])["kind"] == "image"

    # print preview: one copy, same layout as printing, nothing queued
    jobs_before = len(mgr.jobs)
    pv = mgr.preview({"printer": printing.SIM, "files": [a["id"]], "copies": 3, "duplex": "long"})
    assert pv == {"faces": 5, "sheets": 3, "duplex": True, "color": False}, pv   # last sheet has no back
    assert pdftools.inspect(st.tmp_dir / "preview.pdf")[1] == 5 and len(mgr.jobs) == jobs_before

    # landscape → 2-up portrait on the same file, undoable
    info, sf = st.stack_pages(a["id"])
    assert sf["id"] == a["id"] and sf["pages"] == 3 and sf["name"] == a["name"], sf
    assert len(st.list_files()) == len({x["id"] for x in st.list_files()})
    assert st.page_undo(a["id"])["pages"] == 5

    # cleaning dark pages: same file, chosen pages only, undoable
    from PIL import ImageDraw
    dark = Image.new("RGB", (600, 850), (120, 112, 90)); ImageDraw.Draw(dark).rectangle([80, 200, 500, 215], fill=(20, 20, 20))
    dark.save(src / "dark.jpg")
    dk = st.import_path(src / "dark.jpg")["file"]
    from core import docclean
    for mode in docclean.MODES:
        b, a2, info = pdftools.clean_preview(dk["path"], 0, mode, 300)
        assert b[:2] == a2[:2] == b"\xff\xd8" and info["quad"] is None and not info["changed"], info
    assert pdftools.clean_preview(dk["path"], 0, "auto", 300)[2]["mode"] == "whiten"
    test_docclean(src)
    test_cut_helpers()
    test_heic(src)
    cf = st.clean_pages(dk["id"], [], "whiten")
    assert cf["kind"] == "pdf" and cf["pages"] == 1 and st.undo_count(dk["id"]) == 1
    px = pymupdf.open(cf["path"])[0].get_pixmap(dpi=40, colorspace=pymupdf.csGRAY)
    assert px.pixel(5, 5)[0] > 230, px.pixel(5, 5)          # grey-brown paper became white
    expect_error("bad_choice", st.clean_pages, dk["id"], [], "nope")
    assert st.page_undo(dk["id"])["kind"] == "image"
    st.delete_files([dk["id"]])

    # merge / reprint / auto-clean
    out3 = st.new_output_path("m.pdf")
    pdftools.merge([a["path"], img["path"]], out3)
    assert pdftools.inspect(out3)[1] == 6
    again = wait(mgr, mgr.action(ids[0], "reprint")["id"])
    assert again["state"] == "completed" and again["total"] == 10 and again["group"] == ["order", 1, 2]
    st.update_settings({"cleanup_days": 1})
    st.db.execute("UPDATE files SET created=? WHERE id=?", (time.time() - 2 * 86400, a["id"]))
    assert st.cleanup_old() == 1 and all(x["id"] != a["id"] for x in st.list_files())
    st.update_settings({"cleanup_days": 0})

    # «فتح بـ CopyPro»: requests queued by another process are imported and opened once
    woke = []
    st.on_open = lambda: woke.append(1)
    make_pdf(src / "opened.pdf", 2)
    st.post_open([src / "opened.pdf", src / "b.jpg"])    # b.jpg is already in the workspace
    st.post_open([])                                     # just "show the window"
    rows = st.drain_inbox()
    assert [r["name"] for r in rows] == ["opened.pdf", img["name"]] and woke == [1], rows
    assert st.drain_inbox() == [] and not any(st.inbox_dir.iterdir())
    assert sum(1 for e in st.poll(0)["events"] if e["kind"] == "open") == 2

    # phone companion: PIN on every call, only the allowed calls, uploads land as source "mobile"
    import base64, json, urllib.error, urllib.request
    import app as desktop
    from core import mobile
    api = desktop.Api(st, mgr)
    srv = mobile.MobileServer(api, Path(desktop.ROOT) / "web", st)
    api._mobile = srv

    # «حفظ باسم»: one file via the save dialog, several into a folder without overwriting
    out_dir = Path(tempfile.mkdtemp())
    class FakeWin:
        def create_file_dialog(self, kind, save_filename=None, **kw):
            return str(out_dir / save_filename) if save_filename else (str(out_dir),)
    api._window = FakeWin()
    two = [f["id"] for f in st.list_files()][:2]
    assert api.save_as(two[:1])["data"] == str(out_dir) and api.save_as(two)["ok"]
    assert len(list(out_dir.iterdir())) == 3            # the second copy of the first file got a new name

    st.update_settings({"mobile": True, "mobile_pin": "123456"})
    srv.start(0)
    base = f"http://127.0.0.1:{srv.httpd.server_address[1]}"

    def post(name, args, pin="123456"):
        req = urllib.request.Request(f"{base}/api/{name}", json.dumps(args).encode(), {"X-Pin": pin}, method="POST")
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())
    try:
        with urllib.request.urlopen(base + "/") as r:
            assert b"mobile.js" in r.read()
        for path in ("/app.js", "/../app.py", "/index.html"):   # the desktop page and source are not served
            try:
                urllib.request.urlopen(base + path)
                raise AssertionError(path)
            except urllib.error.HTTPError as e:
                assert e.code == 404
        assert post("m_init", [])[1]["ok"]
        assert post("delete_all", [])[0] == 404 and st.list_files()                # not reachable from the phone
        assert post("open_folder", ["home"])[0] == 404
        code, r = post("m_upload", ["phone.pdf", base64.b64encode((src / "opened.pdf").read_bytes()).decode()])
        assert code == 200 and r["data"]["status"] in ("ok", "dup"), r
        up = post("m_upload", ["shot.jpg", base64.b64encode(b"x" * 10).decode()])[1]["data"]
        assert up["status"] == "error", up
        Image.new("RGB", (300, 200), "blue").save(src / "cam.jpg")
        up = post("m_upload", ["cam.jpg", base64.b64encode((src / "cam.jpg").read_bytes()).decode()])[1]["data"]
        assert up["status"] == "ok" and up["file"]["source"] == "mobile", up
        assert post("summary", [{"printer": printing.SIM, "files": [up["file"]["id"]]}])[1]["data"]["sheets"] == 1
        for _ in range(mobile.MAX_FAILS):
            assert post("files", [], pin="000000")[0] == 401
        assert post("files", [])[0] == 429            # locked out even with the right PIN, for a while
        info = api.mobile_info()["data"]
        assert info["on"] and info["pin"] == "123456"
        from core import mdns                           # copypro.local answered while the server runs
        if srv.mdns:
            assert mdns.query("copypro.local") and info["urls"][0].startswith("http://copypro.local:")

        # customers' QR link: no PIN, upload only, only while on, fixed or daily code
        def drop(token, payload):
            req = urllib.request.Request(f"{base}/s/{token}/upload", json.dumps(payload).encode(), method="POST")
            try:
                with urllib.request.urlopen(req) as r:
                    return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read())

        def get(path):
            try:
                with urllib.request.urlopen(base + path) as r:
                    return r.status, r.read()
            except urllib.error.HTTPError as e:
                return e.code, e.read()
        srv.fails.clear()                         # the PIN lockout above also covers the QR link from this address
        st.update_settings({"drop": True, "drop_secret": "ab" * 16})
        tok = srv.drop_token()
        assert get(f"/s/{tok}")[0] == 200 and b"/upload" in get(f"/s/{tok}")[1]
        assert get("/s/wrongcode")[0] == 404
        Image.new("RGB", (200, 300), "green").save(src / "id.jpg")
        payload = {"name": "id.jpg", "customer": "Ahmed", "b64": base64.b64encode((src / "id.jpg").read_bytes()).decode()}
        code, r = drop(tok, payload)
        assert code == 200 and r == {"ok": True, "status": "ok"}, r
        got = [f for f in st.list_files() if f["name"] == "id.jpg"][0]
        assert got["source"] == "mobile" and got["sender"] == "Ahmed"
        seq = st.seq
        assert drop(tok, payload)[1] == {"ok": True, "status": "dup"}             # sent again: still announced
        ev = [e for e in st.poll(seq)["events"] if e["kind"] == "imported"]
        assert ev and ev[0]["source"] == "mobile" and ev[0]["file"]["id"] == got["id"], ev
        assert drop("wrongcode", payload)[0] == 404
        assert drop(tok, {"name": "x.exe", "b64": base64.b64encode(b"MZ").decode()})[1] == {"ok": False, "error": "unsupported_type"}
        try:   # refused without reading it: either the 413 arrives or the client sees the connection closed
            assert drop(tok, {"name": "big.pdf", "b64": "A" * (mobile.DROP_MAX_BODY + 10)})[0] == 413
        except ConnectionError:
            pass
        st.update_settings({"drop_daily": True})
        assert srv.drop_token() != tok and drop(tok, payload)[0] == 404          # the fixed code stops when daily is on
        st.update_settings({"drop": False})
        assert get(f"/s/{srv.drop_token()}")[0] == 404                           # switched off
        st.update_settings({"mobile": False})
        assert post("files", [])[0] == 404 and get("/")[0] == 404                # staff page off, server may still run
        st.update_settings({"drop": True, "drop_daily": False})
        for _ in range(mobile.MAX_FAILS):                                        # guessing the QR link locks out too
            get("/s/guess0000")
        assert get(f"/s/{srv.drop_token()}")[0] == 404 and drop(srv.drop_token(), payload)[0] == 429
    finally:
        srv.stop()
    assert not srv.running

    # compress / delete / stats
    res = pdftools.compress(out2, st.new_output_path("c.pdf"), "strong")
    assert set(res) == {"before", "after", "changed"}
    assert st.stats()["jobs_today"] >= 1
    hist = st.jobs_between(0, 1e12)              # «السجل» tab
    assert hist and hist[0]["created"] >= hist[-1]["created"] and st.jobs_between(0, 1) == []
    assert st.delete_all() == 6   # 4 imported + 1 opened + 1 from the phone + 1 from a customer, 1 removed by auto-clean
    assert not any(st.undo_dir.iterdir())

    # «حذف المطبوع تلقائياً»: a printed file goes after AUTO_DELETE_SEC, a file printing again waits
    st.update_settings({"auto_delete_printed": True})
    mgr.AUTO_DELETE_SEC = 0.3
    make_pdf(src / "gone.pdf", 1)
    g = st.import_path(src / "gone.pdf")["file"]
    gj = wait(mgr, mgr.submit({"printer": printing.SIM, "files": [g["id"]]})["job"]["id"])
    assert gj["state"] == "completed"
    for _ in range(100):
        if not any(f["id"] == g["id"] for f in st.list_files()):
            break
        time.sleep(0.05)
    assert not any(f["id"] == g["id"] for f in st.list_files()), "printed file was not auto-deleted"
    assert any(e["kind"] == "deleted" and g["id"] in e["ids"] for e in st.poll(0)["events"])
    expect_error("file_auto_deleted", mgr.action, gj["id"], "restart", 1)   # resume needs the file: a clear error
    st.update_settings({"auto_delete_printed": False})
    make_pdf(src / "kept.pdf", 1)
    k = st.import_path(src / "kept.pdf")["file"]
    wait(mgr, mgr.submit({"printer": printing.SIM, "files": [k["id"]]})["job"]["id"])
    time.sleep(0.8)
    assert any(f["id"] == k["id"] for f in st.list_files()), "switched off but still deleted"
    print("all core checks passed")


if __name__ == "__main__":
    test_all()
