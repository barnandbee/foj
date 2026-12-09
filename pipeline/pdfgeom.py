"""Geometry helpers for reading values out of the WEF Future of Jobs Report 2027 PDF.

Every value is tagged with how it was obtained:
  - "printed":  the number appears as text in the PDF and is reproduced exactly.
  - "measured": the number is computed from vector shape coordinates (bar ends,
                dot centres) against the chart's own printed axis/gridlines.
                No visual estimation is involved.
  - "colour":   the number is computed by inverting the chart's printed colour
                scale for a cell's exact fill colour (heatmaps without labels).
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
PDF_PATH = ROOT / "data" / "raw" / "report.pdf"
OUT_DIR = ROOT / "site" / "public" / "data"

_pdf = None


def pdf():
    global _pdf
    if _pdf is None:
        _pdf = pdfplumber.open(str(PDF_PATH))
    return _pdf


def page(pno: int) -> "Page":
    """1-based page number, as printed in the PDF viewer."""
    return Page(pdf().pages[pno - 1], pno)


def colour(c) -> tuple | None:
    if c is None:
        return None
    if isinstance(c, (int, float)):
        c = (c, c, c)
    if len(c) == 1:
        c = (c[0], c[0], c[0])
    if len(c) == 4:  # CMYK -> RGB approximation (only used for grouping)
        cc, m, y, k = c
        c = ((1 - cc) * (1 - k), (1 - m) * (1 - k), (1 - y) * (1 - k))
    return tuple(round(float(v), 3) for v in c)


def near(a, b, tol=0.02):
    return a is not None and b is not None and all(abs(x - y) <= tol for x, y in zip(a, b))


NUM_RE = re.compile(r"^[−\-–+]?\$?\d+(?:[.,]\d+)?(?:%|M|k|K|pp)?$")


def parse_num(s: str):
    """Parse a printed number like '−40%', '44%', '1.2M', '994k', '-1M', '+86'."""
    t = s.strip().replace("−", "-").replace("–", "-").replace(",", "")
    t = t.replace("(", "").replace(")", "")
    mult = 1.0
    if t.endswith("%"):
        t = t[:-1]
    elif t.endswith("pp"):
        t = t[:-2]
    elif t.endswith("M"):
        t = t[:-1]
    elif t.lower().endswith("k"):
        t = t[:-1]
        mult = 0.001  # express thousands in millions
    t = t.lstrip("$")
    return float(t) * mult


def is_num(s: str) -> bool:
    return bool(NUM_RE.match(s.strip().replace(",", "")))


@dataclass
class Box:
    x0: float
    top: float
    x1: float
    bottom: float

    def contains(self, o) -> bool:
        cx = (o["x0"] + o["x1"]) / 2
        cy = (o["top"] + o["bottom"]) / 2
        return self.x0 <= cx <= self.x1 and self.top <= cy <= self.bottom


class Page:
    def __init__(self, p, pno):
        self.p = p
        self.pno = pno
        self._words = None

    def words(self, box: Box | None = None, size: float | None = None):
        if self._words is None:
            self._words = self.p.extract_words(
                extra_attrs=["size", "fontname"], keep_blank_chars=False, use_text_flow=False, x_tolerance=1.5, y_tolerance=1.5
            )
        ws = self._words
        if box:
            ws = [w for w in ws if box.contains(w)]
        if size:
            ws = [w for w in ws if abs(w["size"] - size) < 0.3]
        return ws

    def tokens(self, box: Box | None = None, gap=1.2, split_after="%"):
        """Words rebuilt from characters, split at gaps and after `split_after` (for tightly packed labels)."""
        chs = [c for c in self.p.chars if c["text"].strip()]
        if box:
            chs = [c for c in chs if box.contains(c)]
        lines = []
        for c in sorted(chs, key=lambda c: (round(c["top"], 0), c["x0"])):
            for ln in lines:
                if abs(ln[0]["top"] - c["top"]) < 1.0:
                    ln.append(c)
                    break
            else:
                lines.append([c])
        out = []
        for ln in lines:
            ln.sort(key=lambda c: c["x0"])
            cur = []
            for c in ln:
                if cur and (c["x0"] - cur[-1]["x1"] > gap or cur[-1]["text"] in split_after):
                    out.append(cur)
                    cur = []
                cur.append(c)
            if cur:
                out.append(cur)
        return [
            {"text": "".join(c["text"] for c in t), "x0": t[0]["x0"], "x1": t[-1]["x1"], "top": min(c["top"] for c in t),
             "bottom": max(c["bottom"] for c in t), "size": t[0]["size"]}
            for t in out
        ]

    def rects(self, box: Box | None = None, fill=None, tol=0.02):
        rs = [r for r in self.p.rects if r.get("fill")]
        if box:
            rs = [r for r in rs if box.contains(r)]
        if fill is not None:
            rs = [r for r in rs if near(colour(r.get("non_stroking_color")), fill, tol)]
        return rs

    def curves(self, box: Box | None = None):
        cs = list(self.p.curves)
        if box:
            cs = [c for c in cs if box.contains(c)]
        return cs

    def lines(self, box: Box | None = None):
        ls = list(self.p.lines)
        if box:
            ls = [l for l in ls if box.contains(l)]
        return ls

    def colours(self, box: Box | None = None):
        out = {}
        for r in self.rects(box):
            c = colour(r.get("non_stroking_color"))
            out[c] = out.get(c, 0) + 1
        return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def cy(o):
    return (o["top"] + o["bottom"]) / 2


def cx(o):
    return (o["x0"] + o["x1"]) / 2


def text_of(words, sep=" "):
    ws = sorted(words, key=lambda w: (round(w["top"], 0), w["x0"]))
    lines = []
    for w in ws:
        if lines and abs(lines[-1][-1]["top"] - w["top"]) < 1.5:
            lines[-1].append(w)
        else:
            lines.append([w])
    out = []
    for ln in lines:
        out.append(" ".join(w["text"] for w in sorted(ln, key=lambda w: w["x0"])))
    s = sep.join(out)
    s = re.sub(r"(\w)- (\w)", lambda m: m.group(1) + "-" + m.group(2) if m.group(2)[0].isupper() else m.group(1) + m.group(2), s)
    return re.sub(r"\s+", " ", s).strip()


def labels_for_rows(words, row_ys, pitch=None):
    """Assign label words (possibly multi-line) to the nearest row centre."""
    if pitch is None and len(row_ys) > 1:
        ys = sorted(row_ys)
        pitch = min(b - a for a, b in zip(ys, ys[1:]) if b - a > 0.5)
    buckets = {y: [] for y in row_ys}
    for w in words:
        y = cy(w)
        best = min(row_ys, key=lambda r: abs(r - y))
        if pitch is None or abs(best - y) <= pitch * 0.75:
            buckets[best].append(w)
    return {y: text_of(ws) for y, ws in buckets.items()}


class Axis:
    """Linear mapping from page coordinate to data value, fitted on (pos, value) pairs."""

    def __init__(self, pairs):
        pairs = sorted(pairs)
        n = len(pairs)
        if n < 2:
            raise ValueError("need two ticks")
        mx = sum(p for p, _ in pairs) / n
        my = sum(v for _, v in pairs) / n
        sxx = sum((p - mx) ** 2 for p, _ in pairs)
        sxy = sum((p - mx) * (v - my) for p, v in pairs)
        self.k = sxy / sxx
        self.b = my - self.k * mx
        self.resid = max(abs(self(p) - v) for p, v in pairs)
        self.pairs = pairs

    def __call__(self, pos):
        return self.k * pos + self.b

    def length(self, d):
        return abs(self.k * d)

    def inv(self, value):
        return (value - self.b) / self.k


def ticks_from_words(words, axis="x"):
    """Numeric tick labels -> (centre position, value)."""
    out = []
    for w in words:
        if is_num(w["text"]):
            pos = cx(w) if axis == "x" else cy(w)
            out.append((pos, parse_num(w["text"])))
    return out


def snap_ticks_to_gridlines(ticks, grid_positions, tol=6):
    """Replace a tick label's text-centre with the exact gridline coordinate it labels."""
    out = []
    for pos, val in ticks:
        g = min(grid_positions, key=lambda g: abs(g - pos)) if grid_positions else None
        out.append((g if g is not None and abs(g - pos) <= tol else pos, val))
    return out


def gridlines(pg: Page, box: Box, orient="v", min_len=20):
    xs = []
    for l in pg.lines(box):
        if orient == "v" and abs(l["x0"] - l["x1"]) < 0.2 and (l["bottom"] - l["top"]) > min_len:
            xs.append(round(l["x0"], 2))
        if orient == "h" and abs(l["top"] - l["bottom"]) < 0.2 and (l["x1"] - l["x0"]) > min_len:
            xs.append(round(l["top"], 2))
    for r in pg.p.rects:
        if not box.contains(r):
            continue
        if orient == "v" and r["width"] < 0.8 and r["height"] > min_len:
            xs.append(round(cx(r), 2))
        if orient == "h" and r["height"] < 0.8 and r["width"] > min_len:
            xs.append(round(cy(r), 2))
    return sorted(set(xs))


def circle_centres(pg: Page, box: Box, min_d=2.0, max_d=40.0):
    """Unique circle-like curve objects -> centre and diameter."""
    seen = []
    for c in pg.curves(box):
        w = c["x1"] - c["x0"]
        h = c["bottom"] - c["top"]
        if not (min_d <= w <= max_d and abs(w - h) < 0.6):
            continue
        x, y = cx(c), cy(c)
        dup = next((s for s in seen if abs(s["x"] - x) < 0.3 and abs(s["y"] - y) < 0.3), None)
        rec = {
            "x": x,
            "y": y,
            "d": w,
            "fill": colour(c.get("non_stroking_color")) if c.get("fill") else None,
            "stroke": colour(c.get("stroking_color")),
        }
        if dup:
            if rec["fill"] and not dup["fill"]:
                dup["fill"] = rec["fill"]
            dup["d"] = max(dup["d"], w)
            continue
        seen.append(rec)
    return seen


def val(v, src, digits=1, **extra):
    """Value record. Printed values keep their printed precision."""
    if src == "printed":
        out = {"v": v, "src": "printed"}
    else:
        out = {"v": round(v, digits) + 0.0, "src": src}
        if digits == 0:
            out["v"] = int(out["v"])
    out.update({k: x for k, x in extra.items() if x is not None})
    return out


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("&", "and").replace("’", "").replace("'", "")
    s = re.sub(r"\(.*?\)", lambda m: m.group(0)[1:-1], s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1))


def figure_header(pno: int, label: str):
    """Pull the verbatim title, subtitle, source and note for a figure/table/box on a page.

    label: e.g. 'FIGURE 2.2', 'TABLE 4.1', 'FIGURE B3.1'.
    """
    pg = page(pno)
    ws = pg.words()
    kind, num = label.split(" ", 1)
    hit = None
    for i, w in enumerate(ws):
        if w["text"] == kind and i + 1 < len(ws) and ws[i + 1]["text"] == num:
            hit = (w, ws[i + 1])
            break
        if w["text"] == kind + num or (w["text"] == kind and num.startswith(ws[i + 1]["text"]) if i + 1 < len(ws) else False):
            hit = (w, ws[i + 1] if i + 1 < len(ws) else w)
            break
    if hit is None:
        # 'FIGURE 3.13 Core skills in 2032' may be a single run
        for w in ws:
            if w["text"] == num:
                hit = (w, w)
                break
    if hit is None:
        raise ValueError(f"{label} not found on p{pno}")
    top = hit[0]["top"]
    x_left = max(hit[1]["x1"], 140)
    # title: words on the same baseline to the right of the label
    title_ws = [w for w in ws if abs(w["top"] - top) < 2.5 and w["x0"] > x_left - 1]
    title_size = max((w["size"] for w in title_ws), default=9)
    title = text_of(title_ws)
    # continuation lines of the title in the same size, then subtitle lines in smaller size
    below = sorted([w for w in ws if w["top"] > top + 2 and w["x0"] > x_left - 2 and w["top"] < top + 70], key=lambda w: (w["top"], w["x0"]))
    sub_ws = []
    last = top
    for w in below:
        if w["top"] - last > 14:
            break
        if abs(w["size"] - title_size) < 0.3:
            title_ws.append(w)
        else:
            sub_ws.append(w)
        last = max(last, w["top"])
    title = text_of(title_ws)
    subtitle = text_of(sub_ws)
    return {"title": title, "subtitle": subtitle, "top": top}


def source_note(pno: int, after_y: float = 0):
    """Return the verbatim 'Source:' and 'Note:' lines on a page below after_y."""
    pg = page(pno)
    ws = [w for w in pg.words() if w["top"] >= after_y and w["size"] <= 7.2]
    # group into visual lines, splitting at large horizontal gaps (legends share baselines)
    raw = []
    for w in sorted(ws, key=lambda w: (w["top"], w["x0"])):
        if raw and abs(raw[-1]["top"] - w["top"]) < 1.6:
            raw[-1]["ws"].append(w)
        else:
            raw.append({"top": w["top"], "ws": [w]})
    lines = []
    for ln in raw:
        seg = []
        for w in sorted(ln["ws"], key=lambda w: w["x0"]):
            if seg and w["x0"] - seg[-1]["x1"] > 25:
                lines.append({"top": ln["top"], "ws": seg})
                seg = []
            seg.append(w)
        if seg:
            lines.append({"top": ln["top"], "ws": seg})
    lines.sort(key=lambda ln: (ln["top"], ln["ws"][0]["x0"]))
    out = {}
    for key in ("Source:", "Note:"):
        idx = next((i for i, ln in enumerate(lines) if ln["ws"][0]["text"] == key), None)
        if idx is None:
            continue
        x_start = lines[idx]["ws"][0]["x0"]
        block = [w for w in lines[idx]["ws"][1:]]
        last = lines[idx]["top"]
        for ln in lines[idx + 1:]:
            if abs(ln["ws"][0]["x0"] - x_start) > 30 and ln["ws"][0]["x0"] > x_start:
                continue  # a different column on the same band
            if ln["top"] - last > 11 or ln["ws"][0]["text"] in ("Source:", "Note:"):
                break
            if ln["ws"][0]["x0"] < x_start - 2:
                break
            block.extend(ln["ws"])
            last = ln["top"]
        out[key[:-1].lower()] = text_of(block)
    return out


def assign(cost):
    """Minimum-cost one-to-one assignment (Hungarian algorithm). cost: n x m list, n <= m.
    Returns list of column indices, one per row."""
    n, m = len(cost), len(cost[0])
    INF = float("inf")
    u, v = [0.0] * (n + 1), [0.0] * (m + 1)
    p, way = [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], INF, 0
            for j in range(1, m + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    res = [0] * n
    for j in range(1, m + 1):
        if p[j]:
            res[p[j] - 1] = j - 1
    return res


def text_lines(words, gap=4, ytol=1.5):
    """Group words into single-line labels (left to right, small gaps)."""
    lines = []
    for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
        for l in lines:
            if abs(l[-1]["top"] - w["top"]) < ytol and 0 <= w["x0"] - l[-1]["x1"] < gap:
                l.append(w)
                break
        else:
            lines.append([w])
    return [{"text": text_of(l), "x0": l[0]["x0"], "x1": l[-1]["x1"], "top": min(w["top"] for w in l), "bottom": max(w["bottom"] for w in l), "y": cy(l[0])} for l in lines]


def label_points(points, labels, leaders=(), max_cost=16):
    """Match labelled points: each label is anchored at its left/right edge or at the far end of a leader line."""
    import math

    anchors = []
    for lab in labels:
        mid = (lab["x0"] + lab["x1"]) / 2
        a = [(lab["x0"] - 1, lab["y"]), (lab["x1"] + 1, lab["y"]), (mid, lab["top"] - 3), (mid, lab["bottom"] + 3)]
        corners = [(lab["x0"], lab["top"]), (lab["x0"], lab["bottom"]), (lab["x1"], lab["top"]), (lab["x1"], lab["bottom"])]
        for ln in leaders:
            ends = [tuple(ln["pts"][0]), tuple(ln["pts"][-1])]
            for e1, e2 in (ends, ends[::-1]):
                if any(math.hypot(e1[0] - ax, e1[1] - ay) < 4 for ax, ay in a[:4] + corners) or (
                        lab["x0"] - 2 <= e1[0] <= lab["x1"] + 2 and lab["top"] - 3 <= e1[1] <= lab["bottom"] + 3):
                    a.append((e2[0], e2[1]))
        anchors.append(a)
    cost = [[min(math.hypot(p["x"] - ax, p["y"] - ay) for ax, ay in anchors[i]) for p in points] for i in range(len(labels))]
    res = assign(cost)
    out = []
    for i, j in enumerate(res):
        assert cost[i][j] < max_cost, (labels[i]["text"], cost[i][j])
        out.append((labels[i], points[j], cost[i][j]))
    return out


def cell_text(pg, r):
    ws = [w for w in pg.words() if r["x0"] - 0.5 <= cx(w) <= r["x1"] + 0.5 and r["top"] - 0.5 <= cy(w) <= r["bottom"] + 0.5]
    ws.sort(key=lambda w: (round(w["top"] / 2), w["x0"]))
    return text_of(ws)


def rect_table(pno, box: Box, min_w=30):
    """Tables drawn as a grid of filled cell rectangles: returns (header, rows) of verbatim cell text."""
    pg = page(pno)
    cells = [r for r in pg.rects(box) if r["width"] >= min_w and r["width"] < box.x1 - box.x0 - 5 and r["height"] > 8]
    rows = {}
    for r in cells:
        k = round(r["top"])
        rows.setdefault(k, []).append(r)
    out = []
    for k in sorted(rows):
        rs = sorted(rows[k], key=lambda r: r["x0"])
        out.append([cell_text(pg, r) for r in rs])
    return out[0], out[1:]
