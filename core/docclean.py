"""«تنظيف» for page photos and scans: find the paper (local AI model), straighten it, pick the cleaning per page,
then optional fixes (specks, faint text, punch holes, colour). Kept out of pdftools so OpenCV loads only when used."""
import threading
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from . import pdftools
from .errors import AppError

MODES = ("auto", "whiten", "shadow", "invert")
DEFAULTS = {"crop": "none", "deskew": False, "despeckle": False, "bold": False, "keep_color": True,
            "holes": False, "strength": 3, "fit": False, "quad": None, "quads": {}}
DETECT_PX = 1000          # paper search on a copy this big: same corners in the preview and at print size
MAX_SKEW = 6              # degrees searched for a tilted scan


def options(opts):
    """The cleaning options with defaults; bad values refused (they come from the window)."""
    o = {**DEFAULTS, **(opts or {})}
    if o["crop"] not in ("auto", "none"):
        raise AppError("bad_choice", o["crop"])
    o["strength"] = int(o["strength"])
    if not 1 <= o["strength"] <= 5:
        raise AppError("bad_value", "strength")
    for k in ("quad", *(o["quads"] or {}).values()):
        q = o["quad"] if k == "quad" else k
        if q is not None and not (len(q) == 4 and all(len(p) == 2 and all(-.05 <= float(v) <= 1.05 for v in p) for p in q)):
            raise AppError("bad_value", "quad")
    return o


def _sheet_quad(mask):
    """4 corners for the biggest shape in a 0/255 mask. A loose sheet held in the hand has curled corners and wavy
    sides, so the fit is looser than for an ID card: the 4 hull points farthest out (corner-wise) when a tidy
    polygon fit gives more than 4, as long as they still cover most of the shape."""
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None
    hull = cv2.convexHull(max(cnts, key=cv2.contourArea))
    area = cv2.contourArea(hull)
    for eps in (.02, .04, .06):
        q = cv2.approxPolyDP(hull, eps * cv2.arcLength(hull, True), True)
        if len(q) == 4:
            break
    else:
        p = hull.reshape(-1, 2).astype(np.float32)
        s, d = p.sum(axis=1), p[:, 0] - p[:, 1]
        q = np.float32([p[s.argmin()], p[d.argmax()], p[s.argmax()], p[d.argmin()]])
    q = q.reshape(4, 2).astype(np.float32)
    return q if area > 0 and cv2.contourArea(q) >= .82 * area else None


# ---------------------------------------------------------------- the cut-out model (models/, run by OpenCV; nothing leaves the PC)
MODEL = Path(__file__).resolve().parent.parent / "models" / "u2netp.onnx"   # next to core/, also inside the built app
SEG_SIZE = 192          # u2netp input: 99.5 % the same cut-out as at its native 320 px, 3x faster
# an OpenCV Net is not safe to run from two threads. One shared copy is also the faster one: a Net already uses every
# core, so per-thread copies running side by side only fought over them (24 pages: 34 s instead of 19 s).
_nets, _net_lock = {}, threading.Lock()


def _net():
    """The model loaded once; None when its file is missing (the app then works as before, without it)."""
    if MODEL not in _nets:
        try:
            _nets[MODEL] = cv2.dnn.readNetFromONNX(str(MODEL)) if MODEL.exists() else None
        except cv2.error:
            _nets[MODEL] = None
    return _nets[MODEL]


def ai_mask(img):
    """The u2netp cut-out of the main object (0/255, the photo's size), or None without the model."""
    with _net_lock:
        net = _net()
        if net is None:
            return None
        a = np.asarray(img.convert("RGB"))
        x = cv2.resize(a, (SEG_SIZE, SEG_SIZE), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        x = ((x - (.485, .456, .406)) / (.229, .224, .225)).transpose(2, 0, 1)[None].astype(np.float32)
        net.setInput(x)
        m = net.forward()[0, 0]
    m = (m - m.min()) / max(1e-6, float(m.max() - m.min()))
    h, w = a.shape[:2]
    return cv2.resize((m > .5).astype(np.uint8) * 255, (w, h), interpolation=cv2.INTER_LINEAR)


def order_corners(pts):
    """TL, TR, BR, BL whatever order the corners came in (user drags, contour order).
    Clockwise around the centre, starting at the top-left-most point: never picks a point twice at steep tilts."""
    p = [[float(x), float(y)] for x, y in pts]
    cx, cy = sum(x for x, _ in p) / 4, sum(y for _, y in p) / 4
    p.sort(key=lambda q: np.arctan2(q[1] - cy, q[0] - cx))      # y grows downwards, so this is clockwise on screen
    i = min(range(4), key=lambda k: (p[k][0] + p[k][1], p[k][0]))
    out = p[i:] + p[:i]
    return [[int(v) if v == int(v) else v for v in q] for q in out]


def _quad_ok(q):
    """4 finite points making a convex quad (no bow-tie)."""
    q = np.asarray(q, np.float32)
    return q.shape == (4, 2) and np.isfinite(q).all() and cv2.isContourConvex(q.reshape(-1, 1, 2))


def _ordered(q):
    return np.float32(order_corners(q))


def refine(img, corners, reach=None):
    """Corners moved onto the real card edge: each side is fitted, with sub-pixel precision, to the strongest
    brightness step found across it; the new corners are where the fitted sides meet. A side with too little
    edge (a finger, a worn corner) keeps its old line."""
    w, h = img.size
    s = min(1.0, 2400 / max(w, h))
    gray = np.asarray(img.convert("L").resize((max(1, round(w * s)), max(1, round(h * s))), Image.Resampling.BILINEAR))
    gray = cv2.GaussianBlur(gray, (3, 3), 0).astype(np.float32)
    mag = cv2.magnitude(cv2.Sobel(gray, cv2.CV_32F, 1, 0), cv2.Sobel(gray, cv2.CV_32F, 0, 1))
    q = _ordered(corners) * s
    sides = [np.linalg.norm(q[(i + 1) % 4] - q[i]) for i in range(4)]
    R = reach * s if reach else max(6.0, .02 * min(sides))
    centre = q.mean(axis=0)
    offs = np.arange(-R, R + .01, .5, dtype=np.float32)
    lines = []
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        d = (b - a) / max(1e-6, sides[i])
        n = np.float32([-d[1], d[0]])
        if n @ ((a + b) / 2 - centre) < 0:
            n = -n
        base = a + (b - a) * np.linspace(.1, .9, 60, dtype=np.float32)[:, None]
        grid = base[:, None, :] + offs[None, :, None] * n             # 60 points x the offsets across the side
        v = cv2.remap(mag, grid[..., 0].astype(np.float32), grid[..., 1].astype(np.float32), cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_REPLICATE)
        v = v * (1 - .35 * np.abs(offs) / R)                          # prefer the edge nearest the old line
        j = v.argmax(axis=1)
        strong = v[np.arange(len(j)), j] >= max(20.0, .4 * float(v.max()))
        pts = []
        for r in np.nonzero(strong)[0]:
            jj, off = j[r], 0.0
            if 0 < jj < len(offs) - 1:                                # parabola through the peak: sub-pixel offset
                y0, y1, y2 = v[r, jj - 1], v[r, jj], v[r, jj + 1]
                den = y0 - 2 * y1 + y2
                off = float(np.clip(.5 * (y0 - y2) / den, -.5, .5)) if abs(den) > 1e-6 else 0.0
            pts.append(base[r] + (offs[jj] + off * .5) * n)
        if len(pts) >= 12:
            vx, vy, x0, y0 = cv2.fitLine(np.float32(pts), cv2.DIST_HUBER, 0, .01, .01).ravel()
            lines.append((np.float32([x0, y0]), np.float32([vx, vy])))
        else:
            lines.append((a, d))
    out = []
    for i in range(4):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        m = np.array([d1, -d2]).T
        if abs(np.linalg.det(m)) < 1e-6:
            out.append(q[i])
            continue
        t = np.linalg.solve(m, p2 - p1)
        c = p1 + d1 * t[0]
        out.append(c if np.linalg.norm(c - q[i]) <= 2.5 * R else q[i])
    out = np.float32(out)
    if not _quad_ok(out):
        return order_corners((q / s).tolist())
    inset = min(3.0, max(.5, .002 * min(sides)))                      # half a pixel to 3 px inside: no background line
    out = out + (out.mean(axis=0) - out) / np.linalg.norm(out.mean(axis=0) - out, axis=1)[:, None] * inset
    return order_corners((out / s).tolist())


def find_paper(img):
    """The sheet's 4 corners (0-1 of the width/height) in a photo of a page on a table, or None for a flat scan.
    Two looks at the photo: the u2netp cut-out model (ai_mask, 0.3 s) and the brightest big shape (~10 ms).
    The model can stop short of the sheet's edges, so when the bright shape holds the model's quad and is bigger,
    it is the sheet. A quad only counts as paper when what lies outside it is darker than the paper (a table),
    not more white page (a box drawn on a scan)."""
    small = img.convert("RGB")
    small.thumbnail((DETECT_PX, DETECT_PX))
    w, h = small.size
    g = np.asarray(small.convert("L"))
    _, light = cv2.threshold(cv2.GaussianBlur(g, (9, 9), 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # The slow edge search of the ID cards (~2 s) is not worth it here: a flat scan always ended there.
    mask = ai_mask(small)
    model = None if mask is None else _paper_quad(small, g, mask)
    bright = _paper_quad(small, g, light)
    q = model
    if bright is not None and (model is None or (cv2.contourArea(bright) > cv2.contourArea(model)
            and cv2.intersectConvexConvex(model, bright)[0] >= .95 * cv2.contourArea(model))):
        q = bright
    if q is None:
        return None
    return [[round(float(x) / w, 4), round(float(y) / h, 4)] for x, y in order_corners(q)]


def _paper_quad(small, g, mask):
    """The mask's sheet with its sides snapped to the real edges, or None when it does not pass for paper."""
    q = _sheet_quad(mask)
    if q is None:
        return None
    q = np.float32(refine(small, q))
    h, w = g.shape
    if not .25 <= cv2.contourArea(q) / (w * h) <= .95:
        return None
    inside = np.zeros((h, w), np.uint8)
    cv2.fillPoly(inside, [np.int32(np.round(q))], 255)
    inner = cv2.erode(inside, np.ones((15, 15), np.uint8)) > 0
    outer = cv2.dilate(inside, np.ones((15, 15), np.uint8)) == 0
    if outer.sum() < .02 * w * h or np.median(g[outer]) > np.median(g[inner]) - 25:
        return None
    return q


def warp_quad(a, quad):
    """The quad (0-1 corners, tl tr br bl) cut out and made rectangular, at about the photo's own resolution."""
    h, w = a.shape[:2]
    tl, tr, br, bl = q = (np.float32(quad) * [w, h]).astype(np.float32)
    W = round((np.linalg.norm(tr - tl) + np.linalg.norm(br - bl)) / 2)
    H = round((np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)) / 2)
    if W < 20 or H < 20:
        raise AppError("bad_value", "quad")
    m = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [W, 0], [W, H], [0, H]]))
    return cv2.warpPerspective(a, m, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def _rotate(a, deg, border=cv2.BORDER_REPLICATE):
    h, w = a.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1)
    return cv2.warpAffine(a, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=border)


def skew_angle(a):
    """The turn (degrees) that makes the text lines level: the angle where the ink's row profile is sharpest."""
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    k = 800 / max(g.shape)
    if k < 1:
        g = cv2.resize(g, (round(g.shape[1] * k), round(g.shape[0] * k)), interpolation=cv2.INTER_AREA)
    _, ink = cv2.threshold(g, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    if not .003 <= ink.mean() <= .5:      # an empty page or a photo: nothing to level on
        return 0.0
    ink = ink.astype(np.float32)
    score = lambda d: float(_rotate(ink, d, cv2.BORDER_CONSTANT).sum(axis=1).var())
    best = max(np.arange(-MAX_SKEW, MAX_SKEW + .01, .5), key=score)
    best = max(np.arange(best - .4, best + .41, .1), key=score)   # then finer around it
    return round(float(best), 1)


def pick_mode(a):
    """«ذكي»: white on black -> invert; a colour page or photo -> shadow (keeps its colours); else -> whiten."""
    small = cv2.resize(a, (200, round(200 * a.shape[0] / a.shape[1]) or 1), interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
    if np.median(g) < 90:
        return "invert"
    # colour judged after the photo's overall cast is taken out (each channel's bright end set to white):
    # a phone's blue/yellow tint on white paper is not a colour page, a big red area still is
    top = np.percentile(small.reshape(-1, 3), 95, axis=0).clip(1, None)
    flat = np.clip(small * (255 / top), 0, 255).astype(np.uint8)
    hsv = cv2.cvtColor(flat, cv2.COLOR_RGB2HSV)
    if ((hsv[..., 1] > 70) & (hsv[..., 2] > 60)).mean() > .2:
        return "shadow"
    return "whiten"


def remove_holes(o, ppm):
    """Punch holes (dark round spots 4-9 mm wide near a side of the sheet) painted white."""
    h, w = o.shape[:2]
    dark = (cv2.cvtColor(o, cv2.COLOR_RGB2GRAY) < 110).astype(np.uint8)
    n, _, st, _ = cv2.connectedComponentsWithStats(dark, 8)
    lo, hi = 4 * ppm, 9 * ppm
    for x, y, bw, bh, area in st[1:]:
        near = x < .14 * w or x + bw > .86 * w or y < .14 * h or y + bh > .86 * h
        if near and lo <= bw <= hi and lo <= bh <= hi and .75 <= bw / bh <= 1.33 and area >= .6 * bw * bh:
            cv2.circle(o, (int(x + bw / 2), int(y + bh / 2)), int(max(bw, bh) * .62), (255, 255, 255), -1)
    return o


def despeckle(o, ppm, strength):
    """Tiny isolated dots (dust, scanner noise) removed; Arabic letter dots are bigger and stay."""
    dark = (cv2.cvtColor(o, cv2.COLOR_RGB2GRAY) < 140).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(dark, 8)
    most = max(2.0, ((.1 + .06 * strength) * ppm) ** 2)
    tiny = np.nonzero(st[:, cv2.CC_STAT_AREA] <= most)[0]
    tiny = tiny[tiny > 0]
    if len(tiny):
        o[np.isin(lab, tiny)] = 255
    return o


def process(img, mode, opts=None, ppm=200 / 25.4):
    """(cleaned image, info) for one page picture. info: the paper corners used (0-1, for the corner handles),
    the cleaning used (what «ذكي» chose) and the straightening angle. ppm: pixels per mm of img."""
    if mode not in MODES:
        raise AppError("bad_choice", mode)
    o = options(opts)
    a = np.asarray(img.convert("RGB"))
    quad = None
    if o["crop"] != "none":
        quad = o["quad"] or find_paper(img)
        if quad is not None:
            a = warp_quad(a, quad)
    angle = skew_angle(a) if o["deskew"] else 0.0
    if abs(angle) >= .3:
        a = _rotate(a, angle)
    used = pick_mode(a) if mode == "auto" else mode
    lo, hi = 30 + 10 * o["strength"], 245 - 10 * o["strength"]       # strength 3 = the old fixed 60 / 215
    out = np.array(pdftools._clean_image(Image.fromarray(a), used, lo, hi))
    if used != "shadow":   # the fixes below are for text pages; a colour photo is left alone
        if o["holes"]:
            out = remove_holes(out, ppm)
        if o["despeckle"]:
            out = despeckle(out, ppm, o["strength"])
        if o["bold"]:
            out = cv2.erode(out, np.ones((2, 2), np.uint8))
    if not o["keep_color"]:
        out = cv2.cvtColor(cv2.cvtColor(out, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)
    return Image.fromarray(out), {"quad": quad, "mode": used, "angle": angle,
                                  "changed": quad is not None or abs(angle) >= .3}
