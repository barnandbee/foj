"""Generic chart readers built on pdfgeom.

Each reader returns rows of {label, values: {series: {v, src}}}.
Printed labels always win; geometry is used only where no label is printed.
"""
from __future__ import annotations

from pdfgeom import (
    Axis,
    Box,
    circle_centres,
    colour,
    cx,
    cy,
    gridlines,
    is_num,
    labels_for_rows,
    near,
    page,
    parse_num,
    snap_ticks_to_gridlines,
    text_of,
    ticks_from_words,
    val,
)


def pval(text):
    """Printed value: numeric value plus the exact printed text."""
    v = round(parse_num(text), 6)
    if v == int(v):
        v = int(v)
    return {"v": v, "src": "printed", "t": text.replace("-", "−") if text.startswith("-") else text}


def inspect(pno, box=None):
    """Debug helper: colours, gridlines and numeric words on a page region."""
    pg = page(pno)
    box = box or Box(0, 0, 600, 850)
    print("colours", pg.colours(box))
    print("vgrid", gridlines(pg, box, "v"))
    print("hgrid", gridlines(pg, box, "h"))
    nums = [(round(cx(w), 1), round(cy(w), 1), w["text"]) for w in pg.words(box) if is_num(w["text"])]
    print("nums", nums[:80])


def make_axis(pg, plot: Box, tick_box: Box, orient="x", grid=True, drop_edges=False):
    raw = ticks_from_words(pg.words(tick_box), "x" if orient == "x" else "y")
    if drop_edges:
        # end labels are often aligned inward to the plot edge rather than centred on their tick
        raw = sorted(raw)[1:-1]
    ticks = raw
    if grid:
        g = gridlines(pg, Box(plot.x0 - 3, plot.top - 3, plot.x1 + 3, plot.bottom + 3), "v" if orient == "x" else "h")
        ticks = snap_ticks_to_gridlines(raw, g, tol=8)
        if Axis(ticks).resid > 0.6:
            ticks = snap_ticks_to_gridlines(raw, g, tol=11)
        if Axis(ticks).resid > 0.6:
            span = (plot.bottom - plot.top) if orient == "x" else (plot.x1 - plot.x0)
            g = gridlines(pg, Box(plot.x0 - 3, plot.top - 3, plot.x1 + 3, plot.bottom + 3), "v" if orient == "x" else "h", min_len=0.6 * span)
            ticks = snap_ticks_to_gridlines(raw, g, tol=11)
    ax = Axis(ticks)
    if ax.resid > 0.6:
        raise ValueError(f"axis fit poor on p{pg.pno}: {ax.pairs} resid {ax.resid}")
    return ax


def series_of(rect, series, tol):
    c = colour(rect.get("non_stroking_color"))
    for name, col in series.items():
        if isinstance(col, (list, tuple)) and col and isinstance(col[0], (list, tuple)):
            if any(near(c, cc, tol) for cc in col):
                return name
        elif near(c, col, tol):
            return name
    return None


def hbars(
    pno,
    plot: Box,
    label_box: Box,
    series: dict,
    tick_box: Box | None = None,
    axis: Axis | None = None,
    value_box: Box | None = None,
    tol=0.02,
    min_h=2.0,
    row_tol=1.2,
    integer=False,
    end_gap=18,
    value_scale=1.0,
):
    """Horizontal bars (single, grouped, diverging or stacked).

    series: name -> fill colour (or list of colours).
    Values: printed label if present on the row, else bar length measured on the axis.
    """
    pg = page(pno)
    if axis is None and tick_box is not None:
        axis = make_axis(pg, plot, tick_box, "x")
    segs = []
    for r in pg.rects(plot):
        if r["height"] < min_h or r["width"] < 0.05:
            continue
        s = series_of(r, series, tol)
        if s:
            segs.append({"s": s, "x0": r["x0"], "x1": r["x1"], "y": cy(r), "h": r["height"]})
    rows_y = []
    for sg in sorted(segs, key=lambda s: s["y"]):
        if not rows_y or abs(rows_y[-1] - sg["y"]) > row_tol:
            rows_y.append(sg["y"])
    labels = labels_for_rows(pg.words(label_box), rows_y)
    vbox = value_box or Box(plot.x0 - 30, plot.top, plot.x1 + 45, plot.bottom)
    nums = [w for w in pg.words(vbox) if is_num(w["text"])]
    out = []
    for y in rows_y:
        rs = [s for s in segs if abs(s["y"] - y) <= row_tol]
        row_nums = [w for w in nums if abs(cy(w) - y) <= max(2.5, min(s["h"] for s in rs) / 2 + 0.8)]
        assigned = {}
        for w in row_nums:
            x = cx(w)
            inside = [s for s in rs if s["x0"] - 0.5 <= x <= s["x1"] + 0.5]
            if inside:
                s = min(inside, key=lambda s: s["x1"] - s["x0"])
            else:
                right_of = [s for s in rs if 0 <= w["x0"] - s["x1"] <= end_gap]
                left_of = [s for s in rs if 0 <= s["x0"] - w["x1"] <= end_gap]
                if right_of:
                    s = min(right_of, key=lambda s: w["x0"] - s["x1"])
                elif left_of:
                    s = min(left_of, key=lambda s: s["x0"] - w["x1"])
                else:
                    continue
            if s["s"] not in assigned:
                assigned[s["s"]] = w["text"]
        values = {}
        for s in rs:
            if s["s"] in values:
                continue
            if s["s"] in assigned:
                values[s["s"]] = pval(assigned[s["s"]])
            elif axis is not None:
                v = axis.length(s["x1"] - s["x0"]) * value_scale
                values[s["s"]] = val(round(v) if integer else v, "measured", 0 if integer else 1)
        out.append({"label": labels.get(y, ""), "y": round(y, 2), "values": values, "_segs": rs})
    return out, axis


def vbars(
    pno,
    plot: Box,
    series: dict,
    tick_box: Box | None = None,
    label_box: Box | None = None,
    tol=0.02,
    min_w=2.0,
    col_tol=1.5,
):
    """Vertical bars; returns columns left->right with printed values where present."""
    pg = page(pno)
    axis = make_axis(pg, plot, tick_box, "y") if tick_box else None
    bars = []
    for r in pg.rects(plot):
        if r["width"] < min_w:
            continue
        s = series_of(r, series, tol)
        if s:
            bars.append({"s": s, "x": cx(r), "x0": r["x0"], "x1": r["x1"], "top": r["top"], "bottom": r["bottom"]})
    bars.sort(key=lambda b: b["x"])
    nums = [w for w in pg.words(Box(plot.x0 - 5, plot.top - 15, plot.x1 + 5, plot.bottom + 2)) if is_num(w["text"])]
    out = []
    for b in bars:
        cand = [w for w in nums if abs(cx(w) - b["x"]) <= (b["x1"] - b["x0"]) / 2 + 2 and -14 <= b["top"] - w["bottom"] <= 14]
        if cand:
            w = min(cand, key=lambda w: abs(b["top"] - w["bottom"]))
            v = pval(w["text"])
        elif axis:
            v = val(axis.length(b["bottom"] - b["top"]), "measured")
        else:
            v = None
        lab = ""
        if label_box:
            lws = [w for w in page(pno).words(label_box) if abs(cx(w) - b["x"]) < 40]
            lab = text_of(lws)
        out.append({"series": b["s"], "x": round(b["x"], 2), "value": v, "label": lab})
    return out, axis


def heat_cells(pno, grid: Box, tol=0.004, min_size=8, max_size=80):
    """Heatmap cells: rects with fills, plus any printed number inside each cell."""
    pg = page(pno)
    cells = []
    shapes = list(pg.rects(grid)) + [c for c in pg.curves(grid) if c.get("fill")]
    for r in shapes:
        r = dict(r)
        r.setdefault("width", r["x1"] - r["x0"])
        r.setdefault("height", r["bottom"] - r["top"])
        if r["width"] < min_size or r["height"] < min_size * 0.6 or r["width"] > max_size:
            continue
        if any(abs(cx(r) - c["x"]) < 0.5 and abs(cy(r) - c["y"]) < 0.5 for c in cells):
            continue
        cells.append({"x": cx(r), "y": cy(r), "x0": r["x0"], "x1": r["x1"], "top": r["top"], "bottom": r["bottom"], "fill": colour(r.get("non_stroking_color")), "raw_fill": r.get("non_stroking_color")})
    nums = [w for w in pg.words(grid) if is_num(w["text"])]
    for c in cells:
        inside = [w for w in nums if c["x0"] <= cx(w) <= c["x1"] and c["top"] <= cy(w) <= c["bottom"]]
        c["printed"] = inside[0]["text"] if inside else None
    return cells


def cluster(values, tol):
    out = []
    for v in sorted(values):
        if not out or v - out[-1][-1] > tol:
            out.append([v])
        else:
            out[-1].append(v)
    return [sum(c) / len(c) for c in out]


def strip(rows):
    for r in rows:
        r.pop("_segs", None)
        r.pop("y", None)
    return rows


def line_legend(pno, box):
    """Legend of short stroked line samples, each followed by its label."""
    pg = page(pno)
    samples = [o for o in pg.p.objects.get("line", []) + pg.p.objects.get("curve", []) if box.contains(o) and o["x1"] - o["x0"] < 20]
    words = pg.words(box)
    out = []
    samples.sort(key=lambda o: o["x0"])
    for i, s in enumerate(samples):
        nxt = [o["x0"] for o in samples if o["x0"] > s["x1"] and abs(cy(o) - cy(s)) < 3]
        x_end = min(nxt) if nxt else 1e9
        ws = [w for w in words if abs(cy(w) - cy(s)) < 4 and s["x1"] <= w["x0"] < x_end]
        out.append({"label": text_of(sorted(ws, key=lambda w: w["x0"])), "colour": colour(s.get("stroking_color"))})
    return out


def polyline(pno, plot: Box, stroke, xaxis: Axis, yaxis: Axis, xdigits=3, ydigits=2, tol=0.02):
    """Vertices of the stroked path in a given colour, converted to data coordinates (measured)."""
    pg = page(pno)
    cs = [c for c in pg.curves(plot) if not c.get("fill") and near(colour(c.get("stroking_color")), stroke, tol)]
    assert cs, (pno, stroke)
    pts = []
    for c in sorted(cs, key=lambda c: c["x0"]):
        for x, y in c["pts"]:
            pts.append([round(xaxis(x), xdigits), round(yaxis(y), ydigits)])
    return pts
