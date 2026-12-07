"""ID cards on A4 self-check (core/idcards.py). Nothing is printed.
Run: python tests/test_idcards.py"""
import math
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import idcards  # noqa: E402
from core.errors import AppError  # noqa: E402
from core.store import Store  # noqa: E402


def expect_error(code, fn, *a, **kw):
    try:
        fn(*a, **kw)
    except AppError as e:
        assert e.code == code, (e.code, code)
        return
    raise AssertionError(f"expected {code}")


def synth(w=1600, h=1200, angle=12, seed=1):
    """A phone-like photo: light card with a printed (mid-tone) top band, tilted, on a noisy dark background.
    Returns (image, corners TL, TR, BR, BL in pixels)."""
    rng = np.random.default_rng(seed)
    a = rng.integers(30, 90, (h, w, 3), dtype=np.uint8)
    cw = w * 0.5
    ch = cw * 54 / 86
    cx, cy, t = w / 2, h / 2, math.radians(angle)
    pts = []
    for dx, dy in ((-cw / 2, -ch / 2), (cw / 2, -ch / 2), (cw / 2, ch / 2), (-cw / 2, ch / 2)):
        pts.append([cx + dx * math.cos(t) - dy * math.sin(t), cy + dx * math.sin(t) + dy * math.cos(t)])
    cv2.fillPoly(a, [np.array(pts, np.int32)], (230, 230, 220))
    tl, tr, br, bl = (np.array(p) for p in pts)
    stripe = [tl, tr, tr + (br - tr) * 0.2, tl + (bl - tl) * 0.2]
    cv2.fillPoly(a, [np.array(stripe, np.int32)], (120, 150, 200))   # printed header band: darker than the card, lighter than the table
    return Image.fromarray(a), pts


def test_detect_tilted():
    img, true = synth(w=1600, h=1200, angle=12)
    c = idcards.detect_corners(img)
    assert c is not None and all(abs(a - b) < 15 for p, q in zip(c, true) for a, b in zip(p, q)), (c, true)


def test_no_card_returns_none():
    assert idcards.detect_corners(Image.new("RGB", (1200, 900), (245, 245, 245))) is None


def test_exif_and_scale(tmp):
    img, true = synth(w=4000, h=3000, angle=8)
    p = tmp / "rot.jpg"
    ex = Image.Exif()
    ex[0x0112] = 6
    img.rotate(90, expand=True).save(p, exif=ex)          # stored sideways, EXIF says rotate back
    im = idcards.load_image(p)
    assert im.size == (4000, 3000), im.size
    c = idcards.detect_corners(im)
    assert c is not None and max(x for x, _ in c) > 1200   # full-res coords, not the small copy's


def test_corner_order():
    pts = [[100, 90], [10, 10], [12, 95], [98, 8]]
    assert idcards.order_corners(pts) == [[10, 10], [98, 8], [100, 90], [12, 95]]


def test_corner_order_steep():
    # sum/diff picked the same point twice for ~40° tilts with perspective: blank card, no error
    assert idcards.order_corners([[60, 0], [130, 60], [50, 110], [0, 40]]) == [[0, 40], [60, 0], [130, 60], [50, 110]]
    assert idcards.order_corners([[50, 0], [100, 50], [50, 100], [0, 50]]) == [[0, 50], [50, 0], [100, 50], [50, 100]]   # diamond
    for ang in range(0, 360, 7):                       # any tilt: 4 distinct corners, clockwise
        _, pts = synth(w=800, h=600, angle=ang)
        pts = [[round(x), round(y)] for x, y in pts]
        c = idcards.order_corners(pts[::-1])
        assert len({tuple(p) for p in c}) == 4, (ang, c)


def test_fallback_is_not_sure():
    img, true = synth(w=1600, h=1200, angle=10)
    a = np.asarray(img).copy()
    cv2.circle(a, (int(true[1][0]), int(true[1][1])), 90, (230, 230, 220), -1)   # a thumb over a corner, card-coloured
    corners, sure = idcards.detect(Image.fromarray(a))
    assert corners is not None and sure is False          # a guess: the owner must be asked to check it
    corners, sure = idcards.detect(img)
    assert sure is True
    assert idcards.detect_corners(Image.fromarray(a)) is None


def close_to(c, true, tol=15):
    return c is not None and all(abs(a - b) < tol for p, q in zip(c, true) for a, b in zip(p, q))


def test_detect_hard_cases():
    img, true = synth(w=1600, h=1200, angle=9, seed=4)
    a = np.asarray(img).copy()
    mid = ((np.array(true[0]) + np.array(true[3])) / 2).astype(int)        # a finger across the left edge
    cv2.line(a, tuple(mid - [60, 0]), tuple(mid + [90, 0]), (190, 150, 130), 46)
    c, _ = idcards.detect(Image.fromarray(a))
    assert close_to(c, true), (c, true)
    a = np.asarray(img).copy()                                             # a table edge running past the card
    cv2.line(a, (0, int(true[2][1]) + 60), (1600, int(true[2][1]) + 60), (200, 200, 200), 6)
    c, sure = idcards.detect(Image.fromarray(a))
    assert close_to(c, true) and sure, (c, true)
    # colour only: a mid-blue card on a grey table of the same brightness
    rng = np.random.default_rng(5)
    a = rng.integers(118, 126, (1200, 1600, 3), dtype=np.uint8)
    cv2.fillPoly(a, [np.array(true, np.int32)], (60, 120, 210))
    c, _ = idcards.detect(Image.fromarray(a))
    assert close_to(c, true), (c, true)


def test_refine_snaps_to_edge():
    img, true = synth(w=1600, h=1200, angle=12)
    off = [[x + dx, y + dy] for (x, y), (dx, dy) in zip(true, [(7, -6), (-6, -7), (-7, 6), (6, 7)])]
    r = idcards.refine(img, off)
    assert close_to(r, true, 3), (r, true)


def test_detect_speed():
    import time
    img, _ = synth(w=4000, h=3000, angle=8)
    t0 = time.perf_counter()
    idcards.detect(img)
    assert time.perf_counter() - t0 < 6, time.perf_counter() - t0   # a phone photo at full size, at the counter


def test_quality():
    from PIL import ImageFilter
    img, true = synth(w=1600, h=1200, angle=10)
    a = np.asarray(img).copy()
    for y in range(470, 760, 22):
        cv2.line(a, (520, y), (1000, y + 80), (40, 40, 40), 3)              # print on the card face
    img = Image.fromarray(a)
    codes = lambda im, q: [i["code"] for i in idcards.quality(im, q, idcards.warp(im, q, 86, 54), 86)]
    assert codes(img, true) == [], codes(img, true)
    assert "q_blur_bad" in codes(img.filter(ImageFilter.GaussianBlur(8)), true)
    small = img.resize((640, 480))
    assert "q_dpi_bad" in codes(small, [[x * .4, y * .4] for x, y in true])
    cut = [[0, 283], [1238, 422], [1150, 917], [362, 778]]                   # one corner on the photo's edge
    assert "q_cut" in codes(img, cut)
    dark = Image.fromarray((np.asarray(img) * .2).astype(np.uint8))
    assert "q_dark" in codes(dark, true)


def test_layout_front_left():
    one = [{"kind": "unified", "front": "f", "back": "b"}]
    f, b = sorted(idcards.layout(one, idcards.DEFAULT_SIZES, None, "left")[0], key=lambda s: s["side"] != "front")
    assert f["x"] < b["x"]
    expect_error("bad_choice", idcards.layout, one, idcards.DEFAULT_SIZES, None, "up")


def test_warp_size():
    img, true = synth(w=1600, h=1200, angle=12)
    out = idcards.warp(img, true, 86, 54)
    assert out.size == (round(86 / 25.4 * 600), round(54 / 25.4 * 600)), out.size
    assert out.getpixel((out.width // 2, out.height * 3 // 4))[0] > 180   # card face, not background


def test_bad_image(tmp):
    (tmp / "x.jpg").write_bytes(b"not an image")
    expect_error("invalid_image", idcards.load_image, tmp / "x.jpg")


def test_layout_one_person():
    pages = idcards.layout([{"kind": "unified", "front": "f", "back": "b"}], idcards.DEFAULT_SIZES)
    assert len(pages) == 1 and len(pages[0]) == 2
    f, b = sorted(pages[0], key=lambda s: s["side"] != "front")
    assert f["x"] > b["x"] and f["y"] == b["y"] == 5 and f["w"] == 86 and f["h"] == 54


def test_layout_family_overflow():
    cards = [{"kind": "unified", "front": "f", "back": "b"} for _ in range(6)] + [{"kind": "unified", "front": "f", "back": None}]
    pages = idcards.layout(cards, idcards.DEFAULT_SIZES)
    assert [len(p) for p in pages] == [10, 3], [len(p) for p in pages]
    assert all(s["y"] + s["h"] <= 297 - 5 for p in pages for s in p)


def test_layout_passport_and_mixed():
    cards = [{"kind": "passport", "front": "p", "back": None}] * 4 + [{"kind": "unified", "front": "f", "back": "b"}]
    pages = idcards.layout(cards, idcards.DEFAULT_SIZES)
    assert [len(p) for p in pages] == [3, 3], [len(p) for p in pages]   # kinds share a sheet, in the order added
    assert [s["card"] for s in pages[1]] == [3, 4, 4]


def test_layout_wide_two_sided_stacks():
    pages = idcards.layout([{"kind": "ration", "front": "f", "back": "b"}], idcards.DEFAULT_SIZES)
    f, b = sorted(pages[0], key=lambda s: s["side"] != "front")
    assert f["x"] == b["x"] and b["y"] == f["y"] + 88 + 4


def test_layout_spacing():
    one = [{"kind": "unified", "front": "f", "back": "b"}]
    f, b = sorted(idcards.layout(one, idcards.DEFAULT_SIZES, {"margin": 10, "gap": 0})[0], key=lambda s: s["side"] != "front")
    assert f["y"] == 10 and f["x"] - b["x"] == 86             # gap 0: the two sides touch
    cards = one * 6
    assert [len(p) for p in idcards.layout(cards, idcards.DEFAULT_SIZES, {"margin": 5, "gap": 20})] == [8, 4]   # 4 rows fit, not 5
    pages = idcards.layout(one, idcards.DEFAULT_SIZES, {"margin": 5, "gap": 30})   # 2*86+30 > 200: back goes under the front
    f, b = sorted(pages[0], key=lambda s: s["side"] != "front")
    assert f["x"] == b["x"] and b["y"] == f["y"] + 54 + 30
    assert idcards.layout(cards, idcards.DEFAULT_SIZES) == idcards.layout(cards, idcards.DEFAULT_SIZES, {"margin": 5, "gap": 4})
    expect_error("bad_value", idcards.layout, one, idcards.DEFAULT_SIZES, {"margin": -1, "gap": 4})
    expect_error("bad_value", idcards.layout, one, idcards.DEFAULT_SIZES, {"margin": "x", "gap": 4})


def test_layout_split():
    cards = [{"kind": "unified", "front": "f", "back": "b"}] * 3 + [{"kind": "unified", "front": "f", "back": None}]
    fronts, backs = idcards.layout(cards, idcards.DEFAULT_SIZES, split=True)
    assert [s["side"] for s in fronts] == ["front"] * 4 and [s["card"] for s in backs] == [0, 1, 2]
    for f, b in zip(fronts, backs):   # two-sided, long edge: each back sits exactly behind its front
        assert b["y"] == f["y"] and abs(b["x"] - (210 - f["x"] - f["w"])) < 1e-9
    assert fronts[0]["x"] > fronts[1]["x"]   # first card on the right
    many = idcards.layout([cards[0]] * 21, idcards.DEFAULT_SIZES, split=True)
    assert [len(p) for p in many] == [10, 10, 10, 10, 1, 1]   # 2 columns x 5 rows a sheet, each sheet followed by its backs


def test_tune():
    im = Image.new("RGB", (400, 250), (100, 100, 100))
    im.paste((0, 0, 0), (0, 0, 400, 12))                       # a dark line left on the top edge
    assert idcards.tune(im) is im                               # defaults: untouched
    assert idcards.tune(im, (150, 100, 100)).getpixel((200, 125))[0] > 140
    t = idcards.tune(im, trim=1)                                # 1 mm = 24 px at 600 dpi: the line is gone
    assert t.size == im.size and t.getpixel((200, 2))[0] > 80
    expect_error("bad_value", idcards.tune, im, (10, 100, 100))
    expect_error("bad_value", idcards.tune, im, trim=11)


def test_match_original():
    import cv2 as _cv
    rng = np.random.default_rng(7)
    h, w = 540, 860
    lab = np.zeros((h, w, 3), np.float32)                    # a clean card: reference paper, a b-axis pattern, dark text
    lab[..., 0] = idcards.REF_PAPER["L"]
    lab[..., 1] = idcards.REF_PAPER["a"]
    lab[..., 2] = idcards.REF_PAPER["b"] + 14 * np.sin(np.mgrid[0:h, 0:w][1] / 40)
    for y in range(150, 500, 45):
        lab[y:y + 8, 450:800, 0] = 40
    clean = _cv.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), _cv.COLOR_LAB2RGB).astype(np.float32)
    xx = np.mgrid[0:h, 0:w][1]
    bad = np.clip((clean * [1.0, .9, .7] * .8 * (.55 + .45 * xx / w)[..., None]) * .85 + 25 + rng.normal(0, 2, clean.shape), 0, 255)
    out = np.asarray(idcards.enhance(Image.fromarray(bad.astype(np.uint8)), "original")).astype(np.float32)
    assert out.shape == clean.shape
    assert np.abs(out - clean).mean() < .25 * np.abs(bad - clean).mean(), (np.abs(out - clean).mean(), np.abs(bad - clean).mean())
    paper = _cv.cvtColor(out.astype(np.uint8), _cv.COLOR_RGB2LAB)[20:120, 20:400].reshape(-1, 3).mean(0)
    assert abs(paper[0] - idcards.REF_PAPER["L"]) < 12 and abs(paper[1] - idcards.REF_PAPER["a"]) < 4, paper
    text = _cv.cvtColor(out.astype(np.uint8), _cv.COLOR_RGB2LAB)[152:156, 500:750, 0].mean()
    assert text < 80, text                                    # text stays dark


def test_enhance_modes():
    im = Image.new("RGB", (200, 120), (120, 110, 100))
    assert idcards.enhance(im, "light").size == im.size and idcards.enhance(im, "shadow").size == im.size
    assert idcards.enhance(im, "original").size == im.size
    expect_error("bad_choice", idcards.enhance, im, "x")


def test_sizes_setting(tmp):
    st = Store(tmp / "h")
    assert st.settings()["id_sizes"]["passport"] == [125, 88, 1]
    st.update_settings({"id_sizes": {**st.settings()["id_sizes"], "ration": [150, 100, 2]}})
    assert st.settings()["id_sizes"]["ration"] == [150, 100, 2]
    assert idcards.DEFAULT_SIZES["ration"] == [125, 88, 2]   # the setting is a copy, defaults untouched
    assert st.settings()["id_spacing"] == {"margin": 5, "gap": 4}
    st.update_settings({"id_spacing": {"gap": 0}})
    assert st.settings()["id_spacing"] == {"margin": 5, "gap": 0}             # merged, 0 kept
    expect_error("bad_value", st.update_settings, {"id_spacing": {"margin": 99}})
    assert Store(tmp / "h").settings()["id_spacing"]["gap"] == 0               # survives a restart
    # the Inbox list's look (Settings): 1-9 only
    assert st.settings()["inbox_style"] == 1
    st.update_settings({"inbox_style": 7})
    assert Store(tmp / "h").settings()["inbox_style"] == 7
    for bad in (0, 10, "3", 2.5, True):
        expect_error("bad_value", st.update_settings, {"inbox_style": bad})


def test_pdf_true_size(tmp):
    card = tmp / "c.png"
    Image.new("RGB", (2031, 1276), "white").save(card)
    pages = idcards.layout([{"kind": "unified", "front": "f", "back": "b"}], idcards.DEFAULT_SIZES)
    out = tmp / "o.pdf"
    idcards.build_pdf(pages, {0: {"front": str(card), "back": str(card)}}, out)
    d = pymupdf.open(out)
    p = d[0]
    assert d.page_count == 1 and abs(p.rect.width - 595.28) < 0.1 and abs(p.rect.height - 841.89) < 0.1
    r = p.get_image_rects(p.get_images()[0][0])[0]
    assert abs(r.width - 86 * 72 / 25.4) < 0.5 and abs(r.height - 54 * 72 / 25.4) < 0.5, r
    d.close()
    assert not list(tmp.glob("*.part"))                       # the temp file was moved into place, nothing left behind


def test_pdf_skips_missing_and_empty(tmp):
    pages = idcards.layout([{"kind": "unified", "front": "f", "back": None}], idcards.DEFAULT_SIZES)
    expect_error("need_images", idcards.build_pdf, pages, {}, tmp / "e.pdf")


def test_api_roundtrip(tmp):
    import app                                   # the pywebview bridge; nothing is shown, no window is made
    st = Store(tmp / "api")
    api = app.Api(st, None)
    img, _ = synth(w=1600, h=1200, angle=10)
    img.save(tmp / "card.jpg")
    fid = st.import_path(tmp / "card.jpg")["file"]["id"]
    r = api.id_card(fid, "unified")
    assert r["ok"], r
    d = r["data"]
    assert d["auto"] is True and Path(d["path"]).exists() and len(d["corners"]) == 4
    assert d["src"].startswith("data:image/jpeg;base64,") and d["thumb"].startswith("data:image/")
    assert Path(d["path"]).parent == st.tmp_dir / "ids"
    flipped = api.id_card(fid, "unified", d["corners"], True)["data"]
    assert flipped["path"] != d["path"] and flipped["auto"] is False   # user-given corners
    assert api.id_card(fid, "nope")["error"] == "bad_choice"
    tuned = api.id_card(fid, "unified", d["corners"], False, "light", [120, 110, 90], 0.5)["data"]
    assert tuned["tone"] == [120, 110, 90] and tuned["trim"] == 0.5 and tuned["path"] != d["path"]
    assert api.id_card(fid, "unified", d["corners"], False, "light", [999, 100, 100])["error"] == "bad_value"
    assert isinstance(d["issues"], list) and all({"code", "level"} <= set(i) for i in d["issues"])
    found = api.id_corners(fid)["data"]
    assert found["found"] and found["sure"] and len(found["corners"]) == 4
    nudged = [[x + 6, y - 5] for x, y in found["corners"]]
    snapped = api.id_corners(fid, nudged)["data"]["corners"]
    assert all(abs(a - b) < 3 for p, q in zip(snapped, found["corners"]) for a, b in zip(p, q)), (snapped, found)
    assert api.id_corners(fid, [[0, 0]])["error"] == "bad_value"
    st.update_settings({"id_front": "left", "id_cut_lines": False})
    lp = api.id_layout([{"kind": "unified", "front": d["path"], "back": d["path"]}])["data"]
    fr, bk = sorted(lp[0], key=lambda s: s["side"] != "front")
    assert fr["x"] < bk["x"]
    out = api.id_pdf(lp, {"0": {"front": d["path"], "back": d["path"]}})["data"]
    with pymupdf.open(out["path"]) as doc:
        assert not doc[0].get_drawings()                        # cut lines off: nothing but the two images
    expect_error("bad_value", st.update_settings, {"id_front": "up"})
    expect_error("bad_value", st.update_settings, {"id_cut_lines": "yes"})
    st.update_settings({"id_front": "right", "id_cut_lines": True})
    pages = api.id_layout([{"kind": "unified", "front": d["path"], "back": None}])["data"]
    f = api.id_pdf(pages, {"0": {"front": d["path"]}})
    assert f["ok"] and f["data"]["kind"] == "pdf", f
    assert api.id_pdf(pages, {"0": {"front": "C:/Windows/win.ini"}})["error"] == "bad_choice"
    j = api.id_jpg(pages + [pages[0]], {"0": {"front": d["path"]}})
    assert j["ok"] and [x["kind"] for x in j["data"]] == ["image", "image"], j   # one picture per sheet
    assert api.id_jpg(pages, {"0": {"front": "C:/Windows/win.ini"}})["error"] == "bad_choice"
    assert "face" in d
    _, true = synth(w=1600, h=1200, angle=10)    # a thumb over a corner: a rough guess, never auto
    a = np.asarray(img).copy()
    cv2.circle(a, (int(true[1][0]), int(true[1][1])), 90, (230, 230, 220), -1)
    Image.fromarray(a).save(tmp / "thumb.jpg")
    g = api.id_card(st.import_path(tmp / "thumb.jpg")["file"]["id"], "unified")["data"]
    assert g["auto"] is False and g["corners"] != idcards.default_corners(img), g["corners"]


def test_cleanup_filters():
    import time
    rng = np.random.default_rng(1)
    base = np.full((1276, 2031, 3), (225, 228, 232), np.uint8)
    cv2.putText(base, "ID 1234567890", (100, 600), cv2.FONT_HERSHEY_SIMPLEX, 4, (20, 20, 20), 12)
    # glare: a burnt-out spot over the text is filled from the card around it, the rest untouched
    g = base.copy()
    cv2.circle(g, (1500, 300), 60, (255, 255, 255), -1)
    out = np.asarray(idcards.deglare(Image.fromarray(g)))
    assert out[300, 1500].max() < 245 and np.array_equal(out[1000, 200], g[1000, 200])
    white = Image.new("RGB", (400, 300), (255, 255, 255))
    assert idcards.deglare(white) is white                      # a white photo is the card, not glare
    # noise: speckle goes, the text stays dark
    noisy = np.clip(base + rng.normal(0, 14, base.shape), 0, 255).astype(np.uint8)
    t = time.time()
    clean = np.asarray(idcards.denoise(Image.fromarray(noisy))).astype(np.float32)
    assert time.time() - t < 1.5, "denoise too slow"
    assert clean[900:1200, 200:1800].std() < .6 * noisy[900:1200, 200:1800].astype(np.float32).std()
    assert clean[560:600, 150:300].min() < 80
    # white balance: a yellow shop-light cast on the paper is made neutral
    yellow = Image.fromarray(np.clip(base * np.array([1.05, 1.0, .8]), 0, 255).astype(np.uint8))
    m = np.asarray(idcards.white_balance(yellow))[900:1200, 200:1800].reshape(-1, 3).mean(axis=0)
    assert m.max() - m.min() < 6, m
    assert idcards.face_score(Image.fromarray(base)) < .5      # a card side with no photo: no face
    for mode in idcards.ENHANCE:
        assert idcards.enhance(Image.fromarray(noisy), mode).size == (2031, 1276)


def test_turns(tmp):
    # an upright side (turned 90/270) gets an upright slot; side by side still fits on A4
    one = [{"kind": "unified", "front": "f", "back": "b", "turn": {"front": 90, "back": 0}}]
    f, b = sorted(idcards.layout(one, idcards.DEFAULT_SIZES)[0], key=lambda s: s["side"] != "front")
    assert (f["w"], f["h"]) == (54, 86) and (b["w"], b["h"]) == (86, 54) and f["x"] + f["w"] <= 205 and b["x"] >= 5
    rows = idcards.layout(one * 3, idcards.DEFAULT_SIZES)[0]
    ys = sorted({s["y"] for s in rows})
    assert all(b - a >= 86 for a, b in zip(ys, ys[1:])), ys      # rows as tall as the upright side: no overlap
    fronts, backs = idcards.layout(one * 2, idcards.DEFAULT_SIZES, split=True)
    assert all((s["w"], s["h"]) == (54, 86) for s in fronts) and all((s["w"], s["h"]) == (86, 54) for s in backs)
    # the cut side image itself is turned: 90 makes it upright
    import app
    st = Store(tmp / "turn")
    api = app.Api(st, None)
    img, _ = synth(w=1600, h=1200, angle=10)
    img.save(tmp / "turn.jpg")
    fid = st.import_path(tmp / "turn.jpg")["file"]["id"]
    d = api.id_card(fid, "unified")["data"]
    for turn, upright in ((90, True), (180, False), (270, True), (True, False)):
        r = api.id_card(fid, "unified", d["corners"], turn)["data"]
        with Image.open(r["path"]) as im:
            assert (im.height > im.width) == upright, (turn, im.size)
    assert api.id_card(fid, "unified", d["corners"], 45)["error"] == "bad_value"


def test_ai_models(tmp):
    img, true = synth(w=1600, h=1200, angle=10)
    q = idcards.ai_corners(img)
    assert q is not None and all(np.hypot(*np.subtract(p, t)) < 3 for p, t in zip(q, idcards.order_corners(true))), q
    a = np.asarray(img).copy()
    cv2.circle(a, (int(true[1][0]), int(true[1][1])), 90, (230, 230, 220), -1)   # a thumb over a corner
    assert idcards.ai_corners(Image.fromarray(a)) is None        # never a confident wrong corner
    # a model file missing (a broken install): everything still works, without the model
    saved, idcards.MODELS = idcards.MODELS, tmp / "no-models"
    idcards._nets.clear()
    try:
        assert idcards.ai_corners(img) is None and idcards.face_score(img) == 0.0
        corners, sure = idcards.detect(img)
        assert sure and all(np.hypot(*np.subtract(p, t)) < 3 for p, t in zip(corners, idcards.order_corners(true)))
    finally:
        idcards.MODELS = saved
        idcards._nets.clear()


def test_heic(tmp):
    st = Store(tmp / "heic")
    try:
        from pillow_heif import from_pillow
    except ImportError:                                        # without pillow-heif: refused cleanly, nothing left in files
        (tmp / "a.heic").write_bytes(b"\x00\x00\x00\x18ftypheic")
        expect_error("unsupported_type", st.import_path, tmp / "a.heic")
        assert not list(st.files_dir.iterdir())
        return
    from_pillow(Image.new("RGB", (300, 200), (200, 50, 50))).save(tmp / "b.heic")
    f = st.import_path(tmp / "b.heic")["file"]
    assert f["name"].endswith(".jpg") and f["kind"] == "image", f


def test_all():
    tmp = Path(tempfile.mkdtemp())
    test_api_roundtrip(tmp)
    test_pdf_true_size(tmp)
    test_pdf_skips_missing_and_empty(tmp)
    test_layout_one_person()
    test_layout_family_overflow()
    test_layout_passport_and_mixed()
    test_layout_wide_two_sided_stacks()
    test_layout_spacing()
    test_layout_split()
    test_cleanup_filters()
    test_ai_models(tmp)
    test_turns(tmp)
    test_tune()
    test_heic(tmp)
    test_match_original()
    test_enhance_modes()
    test_sizes_setting(tmp)
    test_detect_tilted()
    test_no_card_returns_none()
    test_exif_and_scale(tmp)
    test_corner_order()
    test_corner_order_steep()
    test_fallback_is_not_sure()
    test_warp_size()
    test_detect_hard_cases()
    test_refine_snaps_to_edge()
    test_detect_speed()
    test_quality()
    test_layout_front_left()
    test_bad_image(tmp)
    print("all idcards checks passed")


if __name__ == "__main__":
    test_all()
