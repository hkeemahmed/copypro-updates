"""ID cards on A4: find the card in a phone photo, straighten it, lay cards out at true size, render the PDF."""
import io
import os
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from PIL import Image, ImageEnhance, ImageOps

from . import pdftools
from .errors import AppError
from .store import DEFAULTS

DEFAULT_SIZES = DEFAULTS["id_sizes"]   # kind -> [w mm, h mm, sides]; one source of truth, kept in store so startup needs no cv2
PAGE_W, PAGE_H = 210, 297
MARGIN, GAP = 5, 4                     # 5 unified rows: 5 + 5*54 + 4*4 = 291 <= 292
SPACING_MAX = {"margin": 30, "gap": 30}
ENHANCE = ("light", "shadow", "none", "original")

DPI = 600
DETECT_SIDE = 1000       # detection runs on a copy this big: fast, and phone noise is smoothed away
MIN_AREA = 0.15          # a card smaller than this share of the photo is more likely a false edge
RATIO = (1.2, 2.0)       # long/short side: covers 86x54 (1.59) and 125x88 (1.42)


def px(mm):
    return round(mm / 25.4 * DPI)


def load_image(path):
    """RGB image with the phone's EXIF rotation applied."""
    try:
        with Image.open(path) as im:
            return ImageOps.exif_transpose(im).convert("RGB")
    except Exception:
        raise AppError("invalid_image", Path(path).name)


def order_corners(pts):
    """TL, TR, BR, BL whatever order the corners came in (user drags, contour order).
    Clockwise around the centre, starting at the top-left-most point: never picks a point twice at steep tilts."""
    p = [[float(x), float(y)] for x, y in pts]
    cx, cy = sum(x for x, _ in p) / 4, sum(y for _, y in p) / 4
    p.sort(key=lambda q: np.arctan2(q[1] - cy, q[0] - cx))      # y grows downwards, so this is clockwise on screen
    i = min(range(4), key=lambda k: (p[k][0] + p[k][1], p[k][0]))
    out = p[i:] + p[:i]
    return [[int(v) if v == int(v) else v for v in q] for q in out]


def default_corners(img):
    w, h = img.size
    return [[w * .1, h * .1], [w * .9, h * .1], [w * .9, h * .9], [w * .1, h * .9]]


def _plausible(quad, area_min):
    (_, _), (a, b), _ = cv2.minAreaRect(quad.astype(np.float32))
    if min(a, b) <= 0 or cv2.contourArea(quad.astype(np.float32)) < area_min:
        return False
    return RATIO[0] <= max(a, b) / min(a, b) <= RATIO[1]


def detect_corners(img):
    """The card's 4 corners in img pixels (TL, TR, BR, BL), only when found for sure; else None."""
    corners, sure = detect(img)
    return corners if sure else None


# ---------------------------------------------------------------- card detection
# Many candidate quads are collected from different views of the photo (colour channels, straight lines,
# a foreground cut), each one is scored on the edge map, and the winner's sides are fitted to the real edge.
SURE_SCORE = 0.55        # below this the corners are only a suggestion the owner must check
SIDE_MIN = 0.6           # every side must have an edge under at least this share of its length
GRABCUT_BELOW = 0.5      # the slow foreground cut only runs when nothing scored this well
NOISY_EDGES = 0.05       # a colour channel with edges on more than this share of its pixels shows texture, not the card


def _quad_ok(q):
    """4 finite points making a convex quad (no bow-tie)."""
    q = np.asarray(q, np.float32)
    return q.shape == (4, 2) and np.isfinite(q).all() and cv2.isContourConvex(q.reshape(-1, 1, 2))


def _ordered(q):
    return np.float32(order_corners(q))


def _add_from_contour(c, area_img, out):
    hull = cv2.convexHull(c)
    a = cv2.contourArea(hull)
    if not 0.035 * area_img <= a <= 0.985 * area_img:
        return
    peri = cv2.arcLength(hull, True)
    for eps in (0.012, 0.02, 0.03, 0.045, 0.06):     # the first simplification that leaves exactly 4 corners
        ap = cv2.approxPolyDP(hull, eps * peri, True)
        if len(ap) == 4:
            out.append(ap.reshape(4, 2).astype(np.float32))
            break
    out.append(cv2.boxPoints(cv2.minAreaRect(hull)).astype(np.float32))


def _add_contours(binary, mode, limit, area_img, out):
    cs, _ = cv2.findContours(binary, mode, cv2.CHAIN_APPROX_SIMPLE)
    box = lambda c: cv2.boundingRect(c)[2] * cv2.boundingRect(c)[3]
    for c in sorted((c for c in cs if box(c) >= 0.04 * area_img), key=box, reverse=True)[:limit]:
        _add_from_contour(c, area_img, out)


def _add_hough(edges, out):
    """Quads from pairs of long straight lines: still finds the card when a finger breaks one edge."""
    h, w = edges.shape
    m = min(h, w)
    found = cv2.HoughLinesP(edges, 1, np.pi / 180, round(m * .12), minLineLength=round(m * .12), maxLineGap=round(m * .03))
    if found is None:
        return
    lines = []                                        # merged (theta, rho, total length), theta = normal angle in [0, pi)
    for x1, y1, x2, y2 in found.reshape(-1, 4).astype(float):
        th = np.arctan2(x2 - x1, -(y2 - y1))
        rho = x1 * np.cos(th) + y1 * np.sin(th)
        if th < 0:
            th, rho = th + np.pi, -rho
        th, ln = th % np.pi, np.hypot(x2 - x1, y2 - y1)
        for L in lines:
            if abs(L[0] - th) < .045 and abs(L[1] - rho) < 8:
                L[2] += ln
                break
        else:
            lines.append([th, rho, ln])
    lines = sorted(lines, key=lambda L: -L[2])[:18]
    adiff = lambda a, b: min(abs(a - b) % np.pi, np.pi - abs(a - b) % np.pi)

    def meet(a, b):
        c1, s1, c2, s2 = np.cos(a[0]), np.sin(a[0]), np.cos(b[0]), np.sin(b[0])
        det = c1 * s2 - s1 * c2
        return None if abs(det) < 1e-6 else ((a[1] * s2 - b[1] * s1) / det, (c1 * b[1] - c2 * a[1]) / det)

    pairs = [(a, b) for i, a in enumerate(lines) for b in lines[i + 1:]
             if adiff(a[0], b[0]) < .2 and abs(a[1] - (b[1] if abs(a[0] - b[0]) < np.pi / 2 else -b[1])) > .12 * m]
    for i, (a, b) in enumerate(pairs):
        for c, d in pairs[i + 1:]:
            if adiff(a[0], c[0]) < .96:               # the two pairs must cross at roughly a right angle
                continue
            pts = [meet(a, c), meet(c, b), meet(b, d), meet(d, a)]
            if all(p is not None for p in pts):
                out.append(np.float32(pts))
            if len(out) > 4000:
                return


def _sample(mask, pts):
    """mask values at float points; outside the image counts as None (skipped)."""
    h, w = mask.shape
    x, y = np.round(pts[:, 0]).astype(int), np.round(pts[:, 1]).astype(int)
    inside = (x >= 2) & (y >= 2) & (x < w - 2) & (y < h - 2)
    return mask[y[inside], x[inside]] > 0, inside


def _score(q, edges):
    """(score 0..1, weakest side's edge cover, clean: every corner has edge evidence and no side runs on past it)
    of one quad on the edge map."""
    if not _quad_ok(q):
        return 0.0, 0.0, False
    q = _ordered(q)
    h, w = edges.shape
    area = cv2.contourArea(q)
    if not 0.03 * w * h <= area <= 0.985 * w * h:
        return 0.0, 0.0, False
    covers, bad, corners_ok = [], 0, True
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        d = b - a
        hit, inside = _sample(edges, a + d * np.linspace(.08, .92, 43)[:, None])
        covers.append(hit.mean() if hit.size else 0.0)
        # a real card edge stops at the corner; a table edge or a printed line runs on
        for beyond in ([-.16, -.12, -.08], [1.08, 1.12, 1.16]):   # each end on its own
            ext, _ = _sample(edges, a + d * np.array(beyond)[:, None])
            if ext.size >= 2 and ext.mean() > .5:
                bad += 1
        for ends in ([.02, .04, .06], [.94, .96, .98]):   # each end on its own: one hidden corner is enough
            near, _ = _sample(edges, a + d * np.array(ends)[:, None])
            if near.size and near.mean() < .5:        # a thumb or an object over the corner
                corners_ok = False
    angles = []
    for i in range(4):
        u, v = q[i - 1] - q[i], q[(i + 1) % 4] - q[i]
        angles.append(np.degrees(np.arccos(np.clip(u @ v / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9), -1, 1))))
    ang = max(0.0, 1 - max(abs(a - 90) for a in angles) / 40)
    (_, _), (rw, rh), _ = cv2.minAreaRect(q)
    ratio = max(rw, rh) / max(1e-6, min(rw, rh))
    shape = 1.0 if RATIO[0] <= ratio <= RATIO[1] else .6
    size = np.sqrt(min(1.0, area / (.12 * w * h)))
    return float(np.mean(covers) * .8 ** bad * ang * shape * size), float(min(covers)), corners_ok and not bad


def _candidates(img):
    """(scored candidates [(score, weakest side, clean, quad)] in detection pixels, scale to detection pixels)."""
    w, h = img.size
    k = min(1.0, DETECT_SIDE / max(w, h))
    small = np.asarray(img.resize((max(1, round(w * k)), max(1, round(h * k))), Image.Resampling.BILINEAR))
    sh, sw = small.shape[:2]
    area_img = sw * sh
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2LAB)
    channels = [cv2.cvtColor(small, cv2.COLOR_RGB2GRAY), lab[..., 1], lab[..., 2],
                cv2.cvtColor(small, cv2.COLOR_RGB2HSV)[..., 1]]      # a card can differ from the table only in colour
    close, open_ = np.ones((9, 9), np.uint8), np.ones((5, 5), np.uint8)
    edges = np.zeros((sh, sw), np.uint8)
    cands = []
    for i, ch in enumerate(channels):
        b = cv2.morphologyEx(cv2.morphologyEx(cv2.GaussianBlur(ch, (5, 5), 0), cv2.MORPH_CLOSE, close), cv2.MORPH_OPEN, open_)
        gm = cv2.magnitude(cv2.Sobel(b, cv2.CV_32F, 1, 0), cv2.Sobel(b, cv2.CV_32F, 0, 1))
        hi = max(40 if i == 0 else 24, float(np.percentile(gm, 90)) / 4)   # Sobel 3x3 is ~4x the pixel step
        e = cv2.Canny(b, hi * .45, hi)
        if i and np.count_nonzero(e) > NOISY_EDGES * e.size:
            continue                  # texture, not outlines (saturation on a dark, noisy table): this channel only adds noise
        e = cv2.dilate(e, np.ones((3, 3), np.uint8))
        edges |= e
        _add_contours(e, cv2.RETR_LIST, 12, area_img, cands)
        _, t = cv2.threshold(b, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        t = cv2.morphologyEx(cv2.morphologyEx(t, cv2.MORPH_OPEN, open_), cv2.MORPH_CLOSE, close)
        _add_contours(t, cv2.RETR_EXTERNAL, 4, area_img, cands)
        _add_contours(255 - t, cv2.RETR_EXTERNAL, 4, area_img, cands)
    _add_hough(edges, cands)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8))            # scoring tolerates a 2 px miss
    scored = [(*_score(q, edges), q) for q in cands]
    if not scored or max(s[0] for s in scored) < GRABCUT_BELOW:
        _add_grabcut(small, cands, scored, edges)
    area_min = MIN_AREA * area_img
    return [s for s in scored if s[0] > 0 and _plausible(_ordered(s[3]), area_min)], k


def _pick(scored):
    """The candidate that is the card: the best score, or a clean bigger quad holding it."""
    best = max(scored, key=lambda s: s[0])
    # a printed band or an inner frame can score well; when a clearly bigger quad holds it and scores nearly as
    # well, that one is the card itself
    inner = _ordered(best[3])
    outer = [s for s in scored if s is not best and s[2] and s[0] >= .7 * best[0]
             and cv2.contourArea(_ordered(s[3])) >= 1.15 * cv2.contourArea(inner)
             and all(cv2.pointPolygonTest(_ordered(s[3]).reshape(-1, 1, 2), (float(x), float(y)), True) >= -3 for x, y in inner)]
    return max(outer, key=lambda s: s[0]) if outer else best


def detect(img):
    """(corners, sure). sure=False: only a suggestion (a thumb on a corner, a busy table, a soft edge): worth showing,
    but the owner must check it. (None, False): nothing card-like.
    The card-cutout model (ai_corners) goes first: 0.3 s, and it finds a white card on a white table. The edge search
    (up to ~1.5 s) runs only when the model is missing or sees no clean card shape."""
    ai = ai_corners(img)
    if ai is not None:
        return ai, True
    scored, k = _candidates(img)
    if scored:
        score, weakest, clean, q = _pick(scored)
        if score >= SURE_SCORE and weakest >= SIDE_MIN and clean:
            corners = (_ordered(q) + .5) / k - .5                   # pixel centres, back to the full photo
            return order_corners(refine(img, corners)), True
    if not scored:
        return None, False
    return order_corners(((_ordered(q) + .5) / k - .5).tolist()), False


# ----- local AI models (models/, run by OpenCV; nothing leaves the PC) -----
MODELS = Path(__file__).resolve().parent.parent / "models"   # next to core/, also inside the built app (_internal)
SEG_SIZE = 192          # u2netp input: 99.5 % the same cut-out as at its native 320 px, 3x faster
AI_IOU = .96            # least overlap of the found card with the model's cut-out (see ai_corners)
# an OpenCV Net is not safe to run from two threads. One shared copy is also the faster one: a Net already uses every
# core, so per-thread copies running side by side only fought over them (24 pages: 34 s instead of 19 s).
_nets, _net_lock = {}, __import__("threading").Lock()


def _net(name):
    """The model loaded once; None when its file is missing (the app then works as before, without it)."""
    if name not in _nets:
        path = MODELS / name
        try:
            if name.startswith("face"):
                _nets[name] = cv2.FaceDetectorYN.create(str(path), "", (320, 320), .6) if path.exists() else None
            else:
                _nets[name] = cv2.dnn.readNetFromONNX(str(path)) if path.exists() else None
        except cv2.error:
            _nets[name] = None
    return _nets[name]


def ai_mask(img):
    """The u2netp cut-out of the main object (0/255, the photo's size), or None without the model."""
    with _net_lock:
        net = _net("u2netp.onnx")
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


def ai_corners(img):
    """The card's corners from the u2netp cut-out model, snapped onto the real edges (refine); None if no clean card shape."""
    mask = ai_mask(img)
    if mask is None:
        return None
    h, w = mask.shape
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None
    cn = cv2.convexHull(max(cnts, key=cv2.contourArea))
    area = cv2.contourArea(cn)
    if not .08 * w * h <= area <= .98 * w * h:
        return None
    for eps in (.01, .02, .03, .05):                            # the loosest fit that still gives 4 corners
        q = cv2.approxPolyDP(cn, eps * cv2.arcLength(cn, True), True)
        if len(q) == 4:
            break
    else:
        return None
    q = q.reshape(4, 2).astype(np.float32)
    # 4 corners that do not cover the cut-out: not a card. A card's rounded corners cost ~7 %; a round blob ~36 %
    if cv2.contourArea(q) < .88 * area:
        return None
    corners = order_corners(refine(img, q))
    # the snapped card must match the cut-out: clean cards overlap >= 98.5 %, a thumb over a corner ~91 %.
    # Below AI_IOU the photo goes to the edge search, which hands such cases to the owner to check.
    poly = np.zeros((h, w), np.uint8)
    cv2.fillPoly(poly, [np.int32(np.round(corners))], 255)
    fg = mask > 127
    inside = poly > 0
    if (fg & inside).sum() < AI_IOU * (fg | inside).sum():
        return None
    return corners


def face_score(img):
    """The YuNet face model's best confidence (0-1) on a card side: the front has the holder's photo, the back has none.
    (Not used to turn cards: YuNet finds upside-down faces too, with wrong eye/mouth points, so 180° is left to «قلب».)"""
    with _net_lock:
        fd = _net("face_detection_yunet_2023mar.onnx")
        if fd is None:
            return 0.0
        a = np.asarray(img.convert("RGB"))[:, :, ::-1]
        k = 640 / max(a.shape[:2])
        a = cv2.resize(a, (round(a.shape[1] * k), round(a.shape[0] * k)), interpolation=cv2.INTER_AREA)
        fd.setInputSize((a.shape[1], a.shape[0]))
        _, faces = fd.detect(a)
    return 0.0 if faces is None else float(faces[:, -1].max())


def _add_grabcut(small, cands, scored, edges):
    """Foreground cut for busy backgrounds and soft edges; adds its quads (scored) to the lists in place."""
    g = min(1.0, 520 / max(small.shape[:2]))
    tiny = cv2.resize(small, (round(small.shape[1] * g), round(small.shape[0] * g)), interpolation=cv2.INTER_AREA)
    th, tw = tiny.shape[:2]
    mask = np.zeros((th, tw), np.uint8)
    try:
        cv2.grabCut(tiny, mask, (round(tw * .03), round(th * .03), round(tw * .94), round(th * .94)),
                    np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_RECT)
    except cv2.error:
        return
    fg = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
    fg = cv2.morphologyEx(cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    new = []
    _add_contours(fg, cv2.RETR_EXTERNAL, 3, th * tw, new)
    for q in new:
        q = q / g
        cands.append(q)
        scored.append((*_score(q, edges), q))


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


# ---------------------------------------------------------------- photo quality
# Warnings shown under each card side, so a bad photo is retaken while the customer is still at the counter.
Q_BLUR_BAD, Q_BLUR = .006, .015    # Laplacian variance / contrast variance on a 640 px copy: lower = softer
Q_GLARE = .03                      # share of burnt-out (pure white) pixels
Q_DARK, Q_FLAT = 70, 25            # mean brightness, brightness spread
Q_DPI_BAD, Q_DPI = 150, 220        # pixels per inch the card had in the photo


def quality(img, corners, card, w_mm):
    """Problems with one photographed card side, worst first: [{"code", "level": "bad"|"warn", ...}].
    img: the whole photo; corners: the card in it (None = whole photo); card: the straightened card."""
    issues = []
    if corners is not None:
        q = _ordered(corners)
        w, h = img.size
        tol_x, tol_y = w * .003 + 1, h * .003 + 1
        touching = sum(x <= tol_x or x >= w - tol_x or y <= tol_y or y >= h - tol_y for x, y in q)
        if 1 <= touching <= 3:     # 4 = a flat scan filling the photo, which is fine
            issues.append({"code": "q_cut", "level": "warn"})
        long_px = max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[1]))
        dpi = round(long_px / (w_mm / 25.4))
        if dpi < Q_DPI_BAD:
            issues.append({"code": "q_dpi_bad", "level": "bad", "dpi": dpi})
        elif dpi < Q_DPI:
            issues.append({"code": "q_dpi", "level": "warn", "dpi": dpi})
    small = card.convert("L")
    small.thumbnail((640, 640))
    g = np.asarray(small, np.float32)
    m = max(2, round(min(g.shape) * .06))                     # skip the cut edge itself
    inner = g[m:-m, m:-m]
    sharp = cv2.Laplacian(inner, cv2.CV_32F).var() / (inner.var() + 25)
    if sharp < Q_BLUR_BAD:
        issues.append({"code": "q_blur_bad", "level": "bad"})
    elif sharp < Q_BLUR:
        issues.append({"code": "q_blur", "level": "warn"})
    rgb = np.asarray(card.convert("RGB").resize(small.size))
    if (rgb >= 250).all(axis=2).mean() > Q_GLARE:
        issues.append({"code": "q_glare", "level": "warn"})
    if g.mean() < Q_DARK:
        issues.append({"code": "q_dark", "level": "warn"})
    elif g.std() < Q_FLAT:
        issues.append({"code": "q_flat", "level": "warn"})
    issues.sort(key=lambda i: i["level"] != "bad")
    return issues


def warp(img, corners, w_mm, h_mm):
    """The card cut out and straightened, w_mm x h_mm at 600 dpi, always landscape."""
    tl, tr, br, bl = order_corners(corners)
    if np.hypot(*np.subtract(bl, tl)) > np.hypot(*np.subtract(tr, tl)):   # shot portrait: start from the next corner
        tl, tr, br, bl = bl, tl, tr, br
    W, H = px(w_mm), px(h_mm)
    m = cv2.getPerspectiveTransform(np.float32([tl, tr, br, bl]), np.float32([[0, 0], [W, 0], [W, H], [0, H]]))
    return Image.fromarray(cv2.warpPerspective(np.asarray(img), m, (W, H), flags=cv2.INTER_CUBIC,
                                               borderMode=cv2.BORDER_REPLICATE))


# Colours of a clean, new national card, measured on its light background (OpenCV 8-bit Lab: L 0-255, a/b centred
# on 128): near white with a faint cyan, and a printed pattern whose colours swing this much on the b axis.
REF_PAPER = {"L": 239.4, "a": 125.4, "b": 127.8, "sb": 10.5}
INK_L = 20          # the darkest ink is set to this lightness: text crisp, never crushed to a flat black


def _paper_light(L):
    """The card's background lightness at every pixel (its shadow map): shrink, drop the ink with a max filter, blur."""
    h, w = L.shape
    s = cv2.resize(L, (max(1, w // 16), max(1, h // 16)), interpolation=cv2.INTER_AREA)
    s = cv2.GaussianBlur(cv2.dilate(s, np.ones((5, 5), np.uint8)), (0, 0), 3)
    return cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32)


def match_original(img):
    """The card's colours brought to those of a clean, new card: even light, the reference paper white and tint,
    the faded pattern colours restored. Text and the holder's photo keep their own colours (dark and strongly
    coloured pixels are moved less), and nothing is drawn or removed: only colours change."""
    lab = cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2LAB)
    L8, a, b = cv2.split(lab)
    L, a, b = L8.astype(np.float32), a.astype(np.float32), b.astype(np.float32)
    # 1. even light: a hand or phone shadow and light falloff lifted to the brightest paper level
    paper = np.maximum(_paper_light(L8), 1)
    # statistics from every 4th pixel each way: same numbers, ~16x less sorting on a 2.6 MP card
    L = L * (np.percentile(paper[::4, ::4], 90) / paper)
    # 2. paper to the reference white, darkest ink to INK_L, a straight line in between
    bg = L >= np.percentile(L[::4, ::4], 55)
    L = L * (REF_PAPER["L"] / max(1.0, float(np.median(L[::4, ::4][bg[::4, ::4]]))))
    lo = float(np.percentile(L[::4, ::4], 1))
    if lo > INK_L:
        L = INK_L + (L - lo) * (REF_PAPER["L"] - INK_L) / max(1.0, REF_PAPER["L"] - lo)
    L = np.clip(L, 0, 255)
    # 3. colour: background tint moved to the reference, pattern colours as strong as on a new card
    am, bm = float(a[bg].mean()), float(b[bg].mean())
    k = float(np.clip(REF_PAPER["sb"] / max(1.0, float(b[bg].std())), 1.0, 1.6))   # only ever restores, never dulls
    chroma = np.hypot(a - 128, b - 128)
    w = np.clip((L - 110) / 100, 0, 1) * np.clip(1 - (chroma - 18) / 30, 0, 1)     # ink and skin: moved less
    a = (1 - w) * a + w * (REF_PAPER["a"] + (a - am) * k)
    b = (1 - w) * b + w * (REF_PAPER["b"] + (b - bm) * k)
    # 4. gentle sharpening of the lightness only (no colour fringes)
    L = np.clip(L + .6 * (L - cv2.GaussianBlur(L, (0, 0), 1.2)), 0, 255)
    out = cv2.merge([L, np.clip(a, 0, 255), np.clip(b, 0, 255)]).astype(np.uint8)
    return Image.fromarray(cv2.cvtColor(out, cv2.COLOR_LAB2RGB))


def deglare(img):
    """Flash glare (burnt-out white spots) filled in from the card around them. Done on a half-size copy (fast),
    only the glare pixels are replaced. A photo that is mostly white is left alone: that is the card, not glare."""
    rgb = np.asarray(img.convert("RGB"))
    mask = (rgb.min(axis=2) >= 250).astype(np.uint8)
    share = mask.mean()
    if share < .0005 or share > .25:
        return img
    mask = cv2.dilate(mask, np.ones((7, 7), np.uint8))      # the glare's soft rim too
    h, w = mask.shape
    small = cv2.resize(rgb, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    fill = cv2.inpaint(small, cv2.resize(mask, (w // 2, h // 2), interpolation=cv2.INTER_NEAREST), 6, cv2.INPAINT_TELEA)
    fill = cv2.resize(fill, (w, h), interpolation=cv2.INTER_CUBIC)
    soft = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 2)[..., None]   # no hard seam at the edge
    return Image.fromarray((rgb * (1 - soft) + fill * soft).astype(np.uint8))


def denoise(img):
    """Phone-photo noise out, text edges kept: colour speckle smoothed hard (on a quarter-size copy), the lightness
    only lightly and edge-aware (bilateral). Well under a second at 600 dpi, unlike non-local means."""
    lab = cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2LAB)
    L, a, b = cv2.split(lab)
    h, w = L.shape
    def chroma(c):
        s = cv2.medianBlur(cv2.resize(c, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA), 5)
        return cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR)
    L = cv2.bilateralFilter(L, 5, 14, 5)
    return Image.fromarray(cv2.cvtColor(cv2.merge([L, chroma(a), chroma(b)]), cv2.COLOR_LAB2RGB))


def white_balance(img):
    """A yellow/blue cast from the shop light taken out: the card's paper (bright, nearly grey pixels) made neutral.
    Gains are capped so a card that really is tinted keeps its tint."""
    img = img.convert("RGB")
    rgb = np.asarray(img)[::4, ::4].astype(np.float32)   # the paper's colour from every 4th pixel: same answer, fast
    v, s = rgb.max(axis=2), rgb.max(axis=2) - rgb.min(axis=2)
    paper = (v >= np.percentile(v, 75)) & (s <= 60) & (v < 250)   # 60: a strong warm cast still counts as paper
    if paper.sum() < 100:
        return img
    m = rgb[paper].mean(axis=0, dtype=np.float64)   # float32 sums of many pixels drift by several levels
    gain = np.clip(m.mean() / np.maximum(m, 1), .8, 1.25)
    # applied as a lookup table per channel: one pass over the image, no float copy of it
    return img.point([min(255, round(i * g)) for g in gain for i in range(256)])


def warm():
    """Runs the whole cut once on a small blank photo: OpenCV sets up each function on its first call (~1-2 s),
    so the owner's first real card does not pay for it. Called in the background at startup."""
    img = Image.new("RGB", (800, 600), (90, 70, 50))
    img.paste((235, 235, 230), (150, 150, 650, 450))
    corners, _ = detect(img)
    raw = warp(img, corners or default_corners(img), 86, 54)
    quality(img, corners, raw, 86)
    face_score(raw)
    ai_corners(img)
    for mode in ("original", "light", "shadow"):
        enhance(raw, mode)


def enhance(img, mode):
    """Every mode but "none" first takes out flash glare and phone noise (deglare, denoise).
    light: keeps the card's colours, neutral white, lifts contrast; shadow: evens out a hand/phone shadow
    (may whiten the design); original: the colours of a clean, new card (match_original)."""
    if mode not in ENHANCE:
        raise AppError("bad_choice", mode)
    if mode == "none":
        return img
    img = denoise(deglare(img))
    if mode == "original":
        return match_original(img)
    if mode == "light":
        return ImageEnhance.Sharpness(ImageOps.autocontrast(white_balance(img), cutoff=1)).enhance(1.4)
    return pdftools._clean_image(white_balance(img), "shadow")


def spacing(value=None):
    """{margin, gap} in mm, checked: the setting comes from the UI. Missing keys keep the defaults."""
    s = {"margin": MARGIN, "gap": GAP, **(value or {})}
    try:
        s = {k: float(s[k]) for k in ("margin", "gap")}
    except (TypeError, ValueError):
        raise AppError("bad_value", "id_spacing")
    if not all(0 <= s[k] <= SPACING_MAX[k] for k in s):
        raise AppError("bad_value", "id_spacing")
    return s


TONE = (100, 100, 100)        # brightness, contrast, colour in %; 100 = unchanged
TONE_RANGE, TRIM_MAX = (20, 200), 10


def tune(img, tone=TONE, trim=0):
    """Owner's fine-tuning after the cut: brightness/contrast/colour in % and trim mm shaved off every edge.
    The card is scaled back to its size, so the printed mm stay exact."""
    try:
        tone, trim = [int(v) for v in tone], float(trim)
    except (TypeError, ValueError):
        raise AppError("bad_value", "tone")
    if len(tone) != 3 or not all(TONE_RANGE[0] <= v <= TONE_RANGE[1] for v in tone) or not 0 <= trim <= TRIM_MAX:
        raise AppError("bad_value", "tone")
    for cls, v in zip((ImageEnhance.Brightness, ImageEnhance.Contrast, ImageEnhance.Color), tone):
        if v != 100:
            img = cls(img).enhance(v / 100)
    n = px(trim)
    if n and 2 * n < min(img.size):
        img = img.crop((n, n, img.width - n, img.height - n)).resize(img.size, Image.Resampling.LANCZOS)
    return img


FRONT = ("right", "left")   # where the front goes when both sides share a row (Arabic readers expect the right)


TURNS = (0, 90, 180, 270)   # how far a card side is turned (clockwise); 90 / 270 stand it upright on the sheet


def _dims(card, side, w, h):
    """The slot (w, h) of one side: a side turned 90 or 270 degrees is upright, so its sides swap."""
    return (h, w) if (card.get("turn") or {}).get(side, 0) in (90, 270) else (w, h)


def _blocks(card, size, margin, gap, front="right"):
    """Rows of one card as a block that never splits across pages: (height, [(side, dx, dy, w, h)])."""
    w, h, sides = size
    back = card.get("back") if sides == 2 else None
    fw, fh = _dims(card, "front", w, h)
    bw, bh = _dims(card, "back", w, h) if back else (0, 0)
    if back and fw + gap + bw <= PAGE_W - 2 * margin:          # side by side
        x0 = (PAGE_W - (fw + gap + bw)) / 2
        fx, bx = (x0 + bw + gap, x0) if front == "right" else (x0, x0 + fw + gap)
        return max(fh, bh), [("front", fx, 0, fw, fh), ("back", bx, 0, bw, bh)]
    if back:                                                    # too wide: back goes under the front
        return fh + gap + bh, [("front", (PAGE_W - fw) / 2, 0, fw, fh), ("back", (PAGE_W - bw) / 2, fh + gap, bw, bh)]
    if sides == 2 and 2 * w + gap <= PAGE_W - 2 * margin:      # front alone keeps its place in the pair's row
        x0 = (PAGE_W - (2 * w + gap)) / 2
        return fh, [("front", x0 + w + gap if front == "right" else x0, 0, fw, fh)]
    return fh, [("front", (PAGE_W - fw) / 2, 0, fw, fh)]


def _split_pages(cards, idx, size, margin, gap, front):
    """Fronts in a grid on one sheet, then their backs on the next sheet, mirrored left-right:
    printed two-sided (long edge) each back lands exactly behind its front.
    Grid cells fit the largest slot of these cards (an upright side makes cells taller); each slot is centred in its cell."""
    w, h, sides = size
    dims = [_dims(cards[i], s, w, h) for i in idx for s in ("front", "back")]
    cw, ch = max(d[0] for d in dims), max(d[1] for d in dims)
    cols = max(1, int((PAGE_W - 2 * margin + gap) // (cw + gap)))
    rows = max(1, int((PAGE_H - 2 * margin + gap) // (ch + gap)))
    x0 = (PAGE_W - (cols * cw + (cols - 1) * gap)) / 2
    pages = []
    for start in range(0, len(idx), cols * rows):
        fronts, backs = [], []
        for n, i in enumerate(idx[start:start + cols * rows]):
            col = n % cols if front == "left" else cols - 1 - n % cols   # Arabic order: first card on the right
            x, y = x0 + col * (cw + gap), margin + (n // cols) * (ch + gap)
            sw, sh = _dims(cards[i], "front", w, h)
            fronts.append({"card": i, "side": "front", "x": x + (cw - sw) / 2, "y": y + (ch - sh) / 2, "w": sw, "h": sh})
            if sides == 2 and cards[i].get("back"):
                sw, sh = _dims(cards[i], "back", w, h)
                backs.append({"card": i, "side": "back", "x": PAGE_W - x - cw + (cw - sw) / 2, "y": y + (ch - sh) / 2, "w": sw, "h": sh})
        pages.append(fronts)
        if backs:
            pages.append(backs)
    return pages


def layout(cards, sizes, space=None, front="right", split=False):
    """Default placements: pages of slots {card, side, x, y, w, h} in mm. Cards fill sheets in the order they were added,
    kinds mixed; only split mode keeps each kind on its own sheets (its grid needs one cell size).
    space: {margin, gap} in mm (the id_spacing setting); None = 5 mm margin, 4 mm gap.
    front: "right" | "left", the front's place when both sides fit on one row (the id_front setting).
    split: fronts on one sheet and backs on the next (for two-sided printing), see _split_pages."""
    if front not in FRONT:
        raise AppError("bad_choice", str(front))
    space = spacing(space)
    margin, gap = space["margin"], space["gap"]
    kinds = list(dict.fromkeys(c["kind"] for c in cards))
    pages = []
    for kind in kinds:
        if kind not in sizes:
            raise AppError("bad_choice", kind)
        w, h, _ = sizes[kind]
        if max(w, h) > PAGE_W - 2 * margin or h > PAGE_H - 2 * margin:
            raise AppError("bad_value", kind)                  # bigger than the page inside the margins, upright too
        if split:
            pages += _split_pages(cards, [i for i, c in enumerate(cards) if c["kind"] == kind], sizes[kind], margin, gap, front)
    if split:
        return pages
    page, y = [], margin
    for i, c in enumerate(cards):
        bh, slots = _blocks(c, sizes[c["kind"]], margin, gap, front)
        if page and y + bh > PAGE_H - margin:
            pages.append(page)
            page, y = [], margin
        page += [{"card": i, "side": side, "x": x, "y": y + dy, "w": sw, "h": sh} for side, x, dy, sw, sh in slots]
        y += bh + gap
    if page:
        pages.append(page)
    return pages


def build_pdf(pages, images, out, cut_lines=True, gray=False):
    """A4 PDF with every slot's card image at its exact mm rect. images[card][side] = processed card image path."""
    MM = pdftools.MM
    doc = pymupdf.open()
    drawn = 0
    for slots in pages:
        page = doc.new_page(width=pdftools.A4[0], height=pdftools.A4[1])
        for s in slots:
            path = images.get(s["card"], {}).get(s["side"])
            if not path:
                continue
            with Image.open(path) as im:
                buf = io.BytesIO()
                im.convert("L" if gray else "RGB").save(buf, "JPEG", quality=92)
            rect = pymupdf.Rect(s["x"] * MM, s["y"] * MM, (s["x"] + s["w"]) * MM, (s["y"] + s["h"]) * MM)
            page.insert_image(rect, stream=buf.getvalue(), keep_proportion=False)
            if cut_lines:
                page.draw_rect(rect, color=(0.6, 0.6, 0.6), width=0.3)
            drawn += 1
    if not drawn:
        doc.close()
        raise AppError("need_images")
    # written next to out, reopened and checked, then moved into place: a full disk or a crash
    # mid-save never leaves a broken PDF under the real name
    out = Path(out)
    tmp = out.with_name(out.name + ".part")
    try:
        doc.save(str(tmp), garbage=3, deflate=True)
        doc.close()
        with pymupdf.open(str(tmp)) as check:
            if check.page_count != len(pages):
                raise AppError("invalid_pdf")
        os.replace(tmp, out)
    finally:
        if not doc.is_closed:
            doc.close()
        tmp.unlink(missing_ok=True)
