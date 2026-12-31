"""«تنظيف» for page photos and scans: find the paper (local AI model), straighten it, pick the cleaning per page,
then optional fixes (specks, faint text, punch holes, colour). Kept out of pdftools so OpenCV loads only when used."""
import cv2
import numpy as np
from PIL import Image

from . import idcards, pdftools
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


def find_paper(img):
    """The sheet's 4 corners (0-1 of the width/height) in a photo of a page on a table, or None for a flat scan.
    Two looks at the photo: the u2netp cut-out model (idcards.ai_mask, 0.3 s) and the brightest big shape (~10 ms).
    The model can stop short of the sheet's edges, so when the bright shape holds the model's quad and is bigger,
    it is the sheet. A quad only counts as paper when what lies outside it is darker than the paper (a table),
    not more white page (a box drawn on a scan)."""
    small = img.convert("RGB")
    small.thumbnail((DETECT_PX, DETECT_PX))
    w, h = small.size
    g = np.asarray(small.convert("L"))
    _, light = cv2.threshold(cv2.GaussianBlur(g, (9, 9), 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # The slow edge search of the ID cards (~2 s) is not worth it here: a flat scan always ended there.
    mask = idcards.ai_mask(small)
    model = None if mask is None else _paper_quad(small, g, mask)
    bright = _paper_quad(small, g, light)
    q = model
    if bright is not None and (model is None or (cv2.contourArea(bright) > cv2.contourArea(model)
            and cv2.intersectConvexConvex(model, bright)[0] >= .95 * cv2.contourArea(model))):
        q = bright
    if q is None:
        return None
    return [[round(float(x) / w, 4), round(float(y) / h, 4)] for x, y in idcards.order_corners(q)]


def _paper_quad(small, g, mask):
    """The mask's sheet with its sides snapped to the real edges, or None when it does not pass for paper."""
    q = _sheet_quad(mask)
    if q is None:
        return None
    q = np.float32(idcards.refine(small, q))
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
