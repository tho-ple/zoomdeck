"""Turns the slide tree into canvas positions. The LLM never writes coordinates.

Units: one frame is W x H at scale 1. Every frame gets centre (x, y), scale s, rotation r.
Depth-1 frames are arranged around the root by the deck layout; deeper frames sit
"inside" their parent (bottom band), so reaching them is a zoom-in.
"""
import math
from dataclasses import dataclass, field

W, H = 1600, 900
DIAG = math.hypot(W, H)
BAND_TOP = 0.08   # inside-band starts this far below the parent's centre (fraction of H)
BAND_BOTTOM = 0.46


@dataclass
class Frame:
    node: dict
    x: float
    y: float
    s: float
    r: float
    depth: int
    branch: int  # index of the depth-1 ancestor (0 for root), drives the accent colour
    kids: list = field(default_factory=list)


def _rot(dx, dy, deg):
    a = math.radians(deg)
    return dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)


def _tilt(i, tilt):
    return tilt * (1, -1, 0.5, -0.5)[i % 4] if tilt else 0


def build(root, layout="radial", tilt=0):
    top = Frame(root, 0, 0, 1, 0, 0, 0)
    kids = root["children"]
    n = len(kids)
    if layout == "zoom":
        top.kids = _inside(top, kids)
        return top
    pos = []
    if layout == "radial":
        R = max(DIAG * 1.25, DIAG * 1.25 / (2 * math.sin(math.pi / n))) if n > 1 else DIAG * 1.1
        rx, ry = R * 1.15, R * 0.85
        start = -90 if n >= 3 else 0
        for i in range(n):
            a = math.radians(start + 360 * i / n)
            pos.append((rx * math.cos(a), ry * math.sin(a)))
    elif layout == "timeline":
        for i in range(n):
            pos.append(((i + 1) * W * 1.3, (H * 0.28) * (1 if i % 2 else -1)))
    elif layout == "grid":
        cols = min(4, math.ceil(math.sqrt(n))) if n else 1
        for i in range(n):
            row, col = divmod(i, cols)
            in_row = min(cols, n - row * cols)
            pos.append(((col - (in_row - 1) / 2) * W * 1.15, H * 1.3 + row * H * 1.2))
    for i, (k, (x, y)) in enumerate(zip(kids, pos)):
        f = Frame(k, x, y, 1, _tilt(i, tilt), 1, i + 1)
        f.kids = _inside(f, k["children"])
        top.kids.append(f)
    return top


def _inside(parent, kids):
    """Place kids as a row/grid of small frames in the parent's bottom band (zoom targets)."""
    n = len(kids)
    if not n:
        return []
    cols = n if n <= 4 else (3 if n in (5, 6) else 4)
    rows = math.ceil(n / cols)
    band_h = (BAND_BOTTOM - BAND_TOP) * H
    cs = min(band_h / H / rows * 0.88, 0.92 / cols / 1.08)   # child scale relative to parent
    cw, ch = W * cs, H * cs
    gx, gy = cw * 1.08, ch * 1.1
    band_mid = (BAND_TOP + BAND_BOTTOM) / 2 * H
    out = []
    for i, k in enumerate(kids):
        row, col = divmod(i, cols)
        in_row = min(cols, n - row * cols)
        dx = (col - (in_row - 1) / 2) * gx
        dy = band_mid + (row - (rows - 1) / 2) * gy
        rx, ry = _rot(dx * parent.s, dy * parent.s, parent.r)
        branch = parent.branch if parent.depth else i + 1
        f = Frame(k, parent.x + rx, parent.y + ry, parent.s * cs, parent.r, parent.depth + 1, branch)
        f.kids = _inside(f, k["children"])
        out.append(f)
    return out


def walk(top):
    """All frames, pre-order."""
    yield top
    for k in top.kids:
        yield from walk(k)


def path(top, back=True):
    """Presentation order: pre-order; with back=True, zoom back out to a parent (depth>=1)
    after its children. Yields (frame, is_revisit)."""
    yield top, False
    for k in top.kids:
        yield from _path(k, back)


def _path(f, back):
    yield f, False
    for k in f.kids:
        yield from _path(k, back)
    if back and f.kids:
        yield f, True


def bbox(top):
    xs, ys = [], []
    for f in walk(top):
        for cx, cy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            dx, dy = _rot(cx * W * f.s / 2, cy * H * f.s / 2, f.r)
            xs.append(f.x + dx)
            ys.append(f.y + dy)
    return min(xs), min(ys), max(xs), max(ys)


def overview(top):
    x0, y0, x1, y1 = bbox(top)
    s = max((x1 - x0) / W, (y1 - y0) / H) * 1.08
    return (x0 + x1) / 2, (y0 + y1) / 2, s
