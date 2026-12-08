"""Part I, Chapter 5: Workforce strategies."""
from __future__ import annotations

from charts import Axis, Box, cluster, hbars, is_num, line_legend, make_axis, polyline, pval, vbars
import re

from entities import match_industry, match_region, match_skill, match_trend
from part1_ch12 import header
from part1_ch3 import legend_items, labelled_scatter
from part1_ch4 import box_list, table_fig
from pdfgeom import assign, circle_centres, colour, cx, cy, gridlines, near, page, parse_num, slug, text_lines, text_of, val

GREY_BG = (0.937, 0.937, 0.937)
WHITE = (1.0, 1.0, 1.0)

FIGURES = []


def full_bar_axis(x0, x1):
    """100% stacked bars with no tick labels: the full bar spans 0-100."""
    return Axis([(x0, 0), (x1, 100)])


MEASURED_SHARE_NOTE = ("Segments without a printed value are measured as a share of the full bar width "
                       "(the bar represents 100%) and are flagged as measured.")


def _ind_row(label):
    if label.strip().lower() == "global":
        return {"global": True}
    e = match_industry(label)
    assert e, label
    return {"entity": e}


# ---------------------------------------------------------------- 5.1 workforce size by industry


def fig_5_1():
    pno = 80
    leg = legend_items(pno, Box(130, 440, 570, 455))
    ser = {slug(l["label"]): l["colour"] for l in leg}
    plot = Box(140, 60, 565, 412)
    rows, _ = hbars(pno, plot, Box(0, 60, 139, 412), ser, tick_box=Box(130, 420, 570, 432), value_box=plot)
    out = []
    for r in rows:
        out.append({"label": r["label"], **_ind_row(r["label"]), "values": r["values"]})
    assert len(out) == 29, len(out)
    return header(pno, "FIGURE 5.1", chapter=5, section="5.1",
                  chart={"kind": "stacked-bar", "unit": "%", "max": 100, "highlight": "Global"},
                  series=[{"key": slug(l["label"]), "label": l["label"]} for l in leg], rows=out,
                  method_note="Small segments with no printed value are measured on the axis and flagged as measured.")


# ---------------------------------------------------------------- 5.2 single stacked bar


def single_stacked(pno, plot, legend_box):
    pg = page(pno)
    leg = legend_items(pno, legend_box)
    ser = {slug(l["label"]): l["colour"] for l in leg}
    segs = [r for r in pg.rects(plot) if any(near(colour(r.get("non_stroking_color")), c) for c in ser.values())]
    ax = full_bar_axis(min(s["x0"] for s in segs), max(s["x1"] for s in segs))
    rows, _ = hbars(pno, plot, Box(0, plot.top, plot.x0 - 1, plot.bottom), ser, axis=ax, value_box=plot)
    assert len(rows) == 1, rows
    return [{"key": slug(l["label"]), "label": l["label"]} for l in leg], rows[0]["values"]


def fig_5_2():
    series, values = single_stacked(82, Box(140, 90, 565, 118), Box(140, 118, 570, 130))
    # p.81: "with only a few respondents rating their importance as very low (1%) or low (4%), as shown in Figure 5.2"
    m = values["very-low-importance"]
    assert m["src"] == "measured" and abs(m["v"] - 1) < 0.6, m
    values["very-low-importance"] = val(1, "printed", measured=m["v"], where="text p.81")
    return header(82, "FIGURE 5.2", chapter=5, section="5.1",
                  chart={"kind": "stacked-bar", "unit": "%", "max": 100},
                  series=series, rows=[{"label": "All employers", "values": values}], method_note=MEASURED_SHARE_NOTE)


FIGURES += [fig_5_1, fig_5_2]


# ---------------------------------------------------------------- glyph grids (5.3, 5.4)


def glyph_grid(pno, box, legend_box):
    """Cells on a grey ground: label above, printed % value, glyph coloured by category."""
    pg = page(pno)
    # legend: small filled curves followed by a label
    sw = sorted([c for c in pg.curves(legend_box) if c.get("fill") and c["x1"] - c["x0"] < 10], key=lambda c: c["x0"])
    lw = pg.words(legend_box)
    legend = []
    for i, s in enumerate(sw):
        x_end = sw[i + 1]["x0"] if i + 1 < len(sw) else 1e9
        legend.append({"label": text_of(sorted([w for w in lw if s["x1"] <= w["x0"] < x_end], key=lambda w: w["x0"])),
                       "colour": colour(s.get("non_stroking_color"))})
    cells = [c for c in pg.curves(box) if c.get("fill") and 50 < c["x1"] - c["x0"] < 70 and near(colour(c.get("non_stroking_color")), GREY_BG)]
    col_xs = cluster([cx(c) for c in cells], 4)
    glyphs = [c for c in pg.curves(box) if c.get("fill") and c["x1"] - c["x0"] < 50 and not near(colour(c.get("non_stroking_color")), GREY_BG)]
    words = [w for w in pg.words(box) if not box_has(legend_box, w)]
    rows = []
    for cell in sorted(cells, key=lambda c: (round(cy(c)), cx(c))):
        gx, gy = cx(cell), cy(cell)
        top = cell["top"]
        vals = [w for w in words if is_num(w["text"]) and abs(cx(w) - gx) < 25 and cell["top"] <= cy(w) <= cell["bottom"]]
        assert len(vals) == 1, (pno, gx, gy, [w["text"] for w in vals])
        g = [c for c in glyphs if abs(cx(c) - gx) < 3 and cell["top"] <= cy(c) <= cell["bottom"]]
        cols = {colour(c.get("non_stroking_color")) for c in g}
        assert len(cols) == 1, (pno, gx, gy, cols)
        col = cols.pop()
        cat = [l["label"] for l in legend if near(l["colour"], col)]
        assert len(cat) == 1, (pno, col, legend)
        lab_words = [w for w in words if top - 50 < w["top"] < top - 5 and not is_num(w["text"])
                     and min(col_xs, key=lambda x: abs(x - cx(w))) == min(col_xs, key=lambda x: abs(x - gx))]
        lines = text_lines(lab_words, gap=6)
        label = " ".join(l["text"] for l in sorted(lines, key=lambda l: l["top"]))
        rows.append({"label": label, "category": cat[0], "values": {"share": pval(vals[0]["text"])}})
    return legend, rows


def box_has(b, w):
    return b.contains(w)


def fig_5_3():
    legend, rows = glyph_grid(83, Box(30, 60, 570, 300), Box(140, 312, 400, 326))
    assert len(rows) == 9, rows
    return header(83, "FIGURE 5.3", chapter=5, section="5.2",
                  chart={"kind": "glyph-grid", "unit": "%", "category_key": "category", "categories": [l["label"] for l in legend]},
                  series=[{"key": "share", "label": "Share of employers"}], rows=rows)


def fig_5_4():
    legend, rows = glyph_grid(84, Box(30, 60, 570, 300), Box(140, 312, 400, 326))
    assert len(rows) == 6, rows
    return header(84, "FIGURE 5.4", chapter=5, section="5.2",
                  chart={"kind": "glyph-grid", "unit": "%", "category_key": "category", "categories": [l["label"] for l in legend]},
                  series=[{"key": "share", "label": "Share of employers"}], rows=rows)


FIGURES += [fig_5_3, fig_5_4]


# ---------------------------------------------------------------- 5.5 talent location by trend


def _fig_5_5_data():
    """All values printed. Panels = the six factors of Figure 5.4; rows = trends grouped by family."""
    pno = 85
    pg = page(pno)
    f54 = fig_5_4()
    factors = sorted([r["label"] for r in f54["rows"]])
    x0s = [144.1 + 72.05 * i for i in range(6)]
    head_words = pg.words(Box(140, 115, 570, 130))
    for i, f in enumerate(factors):
        ws = {w["text"] for w in head_words if x0s[i] - 2 <= cx(w) < x0s[i] + 72}
        assert f.split()[-1] in ws, (f, ws)
    # global averages printed on each panel's axis (between 0% and 100%)
    glob = {}
    for w in pg.tokens(Box(140, 190, 570, 200)):
        if re.fullmatch(r"\d+%", w["text"]) and w["text"] not in ("0%", "100%"):
            i = int((cx(w) - 144.1) // 72.05)
            glob[i] = w["text"]
    assert len(glob) == 6, glob
    for i, f in enumerate(factors):
        ref = next(r for r in f54["rows"] if r["label"] == f)["values"]["share"]["v"]
        assert pval(glob[i])["v"] == ref, (f, glob[i], ref)
    rows, groups, group = [], [], None
    lines = text_lines([w for w in pg.words(Box(0, 130, 139, 600))], gap=6)
    vals = [w for w in pg.tokens(Box(140, 130, 570, 600), gap=2.5, split_after="")]
    for ln in sorted(lines, key=lambda l: l["top"]):
        row_vals = [w for w in vals if abs(cy(w) - ln["y"]) < 2 and "%" in w["text"]]
        if not row_vals:
            group = ln["text"]
            groups.append(group)
            continue
        values, highlight = {}, {}
        for w in row_vals:
            m = re.fullmatch(r"(\d+%)(?:\(([+-−]?[\d.]+pp)\))?", w["text"])
            assert m, w["text"]
            i = int((w["x0"] - 144.1) // 72.05)
            key = slug(factors[i])
            values[key] = pval(m.group(1))
            if m.group(2):
                values[key]["diff_pp"] = m.group(2)
                highlight[key] = True
        assert len(values) == 6, (ln["text"], values)
        rows.append({"label": ln["text"], "group": group, "entity": match_trend(ln["text"]), "values": values,
                     **({"highlight": sorted(highlight)} if highlight else {})})
    return rows, groups, factors, glob


def fig_5_5():
    rows, groups, factors, glob = _fig_5_5_data()
    return header(85, "FIGURE 5.5", chapter=5, section="5.2",
                  chart={"kind": "small-multiple-bars", "unit": "%", "max": 100, "panel_by": "series", "reference": "global"},
                  series=[{"key": slug(f), "label": f, "global": pval(glob[i])} for i, f in enumerate(factors)],
                  groups=groups, rows=rows)


FIGURES += [fig_5_5]


# ---------------------------------------------------------------- 5.6 talent management practices


def fig_5_6():
    pno = 86
    rows, _ = hbars(pno, Box(140, 320, 565, 515), Box(0, 320, 139, 515), {"share": (0.322, 0.569, 1.0)}, tick_box=Box(130, 522, 570, 534))
    assert len(rows) == 16 and all(r["values"]["share"]["src"] == "printed" for r in rows)
    return header(pno, "FIGURE 5.6", chapter=5, section="5.2", chart={"kind": "bar", "unit": "%", "max": 50},
                  series=[{"key": "share", "label": "Share of surveyed organizations"}],
                  rows=[{"label": r["label"], "values": r["values"]} for r in rows])


FIGURES += [fig_5_6]


# ---------------------------------------------------------------- 5.7 talent pools, global bars + regional dots


def _fix_offset_labels(pg, rows, plot, dy=8):
    """Printed values set below the bar end (two-line row labels push them down)."""
    nums = [w for w in pg.words(plot) if is_num(w["text"])]
    for r in rows:
        for k, v in r["values"].items():
            if v["src"] != "measured":
                continue
            seg = [s for s in r["_segs"] if s["s"] == k][0]
            cand = [w for w in nums if abs(w["x0"] - seg["x1"]) < 4 and abs(cy(w) - r["y"]) < dy]
            if len(cand) == 1:
                p = pval(cand[0]["text"])
                assert abs(p["v"] - v["v"]) < 1, (r["label"], p, v)
                r["values"][k] = {**p, "measured": v["v"]}


def fig_5_7():
    pno = 88
    pg = page(pno)
    plot = Box(130, 490, 340, 690)
    ax = make_axis(pg, plot, Box(125, 698, 345, 712), drop_edges=True)
    rows, _ = hbars(pno, plot, Box(0, 490, 129, 690), {"global": (0.498, 0.51, 0.541)}, axis=ax)
    _fix_offset_labels(pg, rows, plot)
    leg = legend_items(pno, Box(130, 725, 570, 760))
    regions = [l["label"] for l in leg]
    for r in regions:
        assert match_region(r), r
    dots = [c for c in pg.curves(Box(345, 490, 570, 700)) if c.get("fill") and c["x1"] - c["x0"] > 0.5]
    col_xs = cluster([cx(d) for d in dots], 3)
    assert len(col_xs) == 9, col_xs
    out = []
    for r in rows:
        assert r["values"]["global"]["src"] == "printed", r
        reg = {}
        for x, l in zip(col_xs, leg):
            d = [c for c in dots if abs(cx(c) - x) < 3 and abs(cy(c) - r["y"]) < 3]
            if not d:
                reg[slug(l["label"])] = None
                continue
            fill = colour(d[0].get("non_stroking_color"))
            reg[slug(l["label"])] = {"above_global": near(fill, l["colour"], 0.03)}
        out.append({"label": r["label"], "values": r["values"], "regions": reg})
    return header(pno, "FIGURE 5.7", chapter=5, section="5.2",
                  chart={"kind": "bar-with-dot-matrix", "unit": "%", "max": 60},
                  series=[{"key": "global", "label": "Global"}],
                  columns=[{"key": slug(l["label"]), "label": l["label"], "entity": match_region(l["label"])} for l in leg],
                  rows=out,
                  method_note=("Regional dots: WEF sizes each dot by the regional share but prints no values or size key, so "
                               "regional shares are not reproduced. A filled dot means the regional share exceeds the global "
                               "share (as stated in the subtitle); an outlined dot means it does not; no dot means none is drawn."))


FIGURES += [fig_5_7]


# ---------------------------------------------------------------- 5.8 skill assessment approaches


def fig_5_8():
    pno = 89
    pg = page(pno)
    plot = Box(140, 390, 440, 572)
    rows, _ = hbars(pno, plot, Box(0, 390, 139, 572), {"y2027": (0.498, 0.51, 0.541)}, tick_box=Box(135, 574, 440, 584))
    assert len(rows) == 8, rows
    swatch = [r for r in pg.rects(Box(140, 600, 160, 615)) if r["width"] < 12]
    drop_col = colour(swatch[0].get("non_stroking_color"))
    years = {}
    for w in pg.words(Box(455, 572, 560, 584)):
        years[w["text"]] = cx(w)
    assert sorted(years) == ["2023", "2025", "2027"], years
    nums = [w for w in pg.words(Box(455, 390, 560, 572)) if is_num(w["text"])]
    bands = [c for c in pg.curves(Box(455, 390, 560, 572)) if c.get("fill") and c["x1"] - c["x0"] > 60]
    out = []
    for r in rows:
        assert r["values"]["y2027"]["src"] == "printed"
        hist = {}
        for w in nums:
            if -12 < cy(w) - r["y"] < 0:
                yr = min(years, key=lambda y: abs(years[y] - cx(w)))
                hist[yr] = pval(w["text"])
        row = {"label": r["label"], "values": r["values"]}
        if hist:
            assert len(hist) == 3, (r["label"], hist)
            band = min(bands, key=lambda b: abs(cy(b) - r["y"]))
            assert abs(cy(band) - r["y"]) < 8, (r["label"], cy(band), r["y"])
            row["history"] = hist
            row["drop_in_relevance"] = near(colour(band.get("non_stroking_color")), drop_col, 0.02)
            assert hist["2027"]["v"] == r["values"]["y2027"]["v"], (r["label"], hist, r["values"])
        out.append(row)
    return header(pno, "FIGURE 5.8", chapter=5, section="5.2",
                  chart={"kind": "bar-with-history", "unit": "%", "max": 70, "history_years": ["2023", "2025", "2027"],
                         "flag": {"key": "drop_in_relevance", "label": "Drop in relevance"}},
                  series=[{"key": "y2027", "label": "2027"}], rows=out)


FIGURES += [fig_5_8]


# ---------------------------------------------------------------- 5.9 public policies


def fig_5_9():
    pno = 90
    rows, _ = hbars(pno, Box(140, 545, 565, 680), Box(0, 545, 139, 680), {"share": (0.498, 0.51, 0.541)}, tick_box=Box(130, 684, 570, 694))
    assert len(rows) == 11 and all(r["values"]["share"]["src"] == "printed" for r in rows)
    return header(pno, "FIGURE 5.9", chapter=5, section="5.2", chart={"kind": "bar", "unit": "%", "max": 50},
                  series=[{"key": "share", "label": "Share of surveyed organizations"}],
                  rows=[{"label": r["label"], "values": r["values"]} for r in rows])


FIGURES += [fig_5_9]


# ---------------------------------------------------------------- 100% stacked bars with axis (5.10, B5.3)


def stacked_fig(pno, plot, legend_box, tick_box, n_rows):
    leg = legend_items(pno, legend_box)
    ser = {slug(l["label"]): l["colour"] for l in leg}
    rows, _ = hbars(pno, plot, Box(0, plot.top, plot.x0 - 1, plot.bottom), ser, tick_box=tick_box, value_box=plot)
    assert len(rows) == n_rows, rows
    return ([{"key": slug(l["label"]), "label": l["label"]} for l in leg],
            [{"label": r["label"], "values": r["values"]} for r in rows])


def fig_5_10():
    series, rows = stacked_fig(91, Box(140, 630, 565, 700), Box(140, 715, 570, 750), Box(130, 706, 570, 716), 5)
    return header(91, "FIGURE 5.10", chapter=5, section="5.3", chart={"kind": "stacked-bar", "unit": "%", "max": 100, "highlight": "Global"},
                  series=series, rows=rows,
                  method_note="Small segments with no printed value are measured on the axis and flagged as measured.")


def box_5_3():
    series, rows = stacked_fig(92, Box(140, 232, 565, 268), Box(140, 283, 570, 316), Box(130, 270, 570, 280), 2)
    d = header(92, "FIGURE B5.3", chapter=5, section="5.3", chart={"kind": "stacked-bar", "unit": "%", "max": 100},
               series=series, rows=rows, partner="ADP", box="Box 5.3",
               method_note="Small segments with no printed value are measured on the axis and flagged as measured.")
    return d


FIGURES += [fig_5_10, box_5_3]


# ---------------------------------------------------------------- Table 5.1 new task types


def _lines_text(words):
    return " ".join(l["text"] for l in sorted(text_lines(words, gap=6), key=lambda l: l["top"]))


def tab_5_1():
    pno = 93
    pg = page(pno)
    hl = sorted({round(l["top"], 1): l for l in pg.lines(Box(20, 280, 575, 680)) if l["x1"] - l["x0"] > 300}.values(), key=lambda l: l["top"])
    top_y, head_y = hl[0]["top"], hl[1]["top"]
    cat_y = [l["top"] for l in hl[1:] if l["x0"] < 100]
    task_y = [l["top"] for l in hl[1:]]
    words = pg.words(Box(20, head_y, 575, 680))
    cats = []
    for a, b in zip(cat_y, cat_y[1:]):
        ws = [w for w in words if a < cy(w) < b and w["x0"] < 140]
        name = [w for w in ws if not is_num(w["text"]) and not w["text"].startswith("(")]
        share = [w for w in ws if re.fullmatch(r"\(\d+%\)", w["text"])]
        bar = [w for w in ws if is_num(w["text"])]
        if not name:
            continue
        assert len(share) == 1 and len(bar) == 1 and share[0]["text"].strip("()") == bar[0]["text"], (name, share, bar)
        cats.append({"label": text_of(name), "y0": a, "y1": b, "value": pval(bar[0]["text"])})
    rows = []
    for a, b in zip(task_y, task_y[1:]):
        ws = [w for w in words if a < cy(w) < b]
        task = [w for w in ws if 140 < w["x0"] < 300]
        if not task:
            continue
        name = [w for w in task if not w["fontname"].endswith("It")]
        desc = [w for w in task if w["fontname"].endswith("It")]
        num = [w for w in ws if 300 < w["x0"] < 400 and is_num(w["text"])]
        ex = [w for w in ws if w["x0"] >= 405]
        assert len(num) == 1, (a, [w["text"] for w in num])
        cat = next(c for c in cats if c["y0"] - 1 <= a and b <= c["y1"] + 1)
        rows.append({"label": _lines_text(name), "description": _lines_text(desc), "category": cat["label"],
                     "values": {"share": pval(num[0]["text"])}, "example": _lines_text(ex)})
    head = [text_of([w for w in pg.words(Box(20, top_y, 575, head_y)) if x0 <= w["x0"] < x1]) for x0, x1 in
            [(20, 140), (140, 300), (300, 405), (405, 575)]]
    assert head == ["Category", "Task", "% of responses", "Example response"], head
    return header(pno, "TABLE 5.1", chapter=5, section="5.3",
                  chart={"kind": "task-table", "unit": "%", "max": 50},
                  columns=[{"key": "category", "label": head[0]}, {"key": "label", "label": head[1]},
                           {"key": "share", "label": head[2]}, {"key": "example", "label": head[3]}],
                  groups=[{"label": c["label"], "values": {"share": c["value"]}} for c in cats],
                  series=[{"key": "share", "label": head[2]}], rows=rows)


FIGURES += [tab_5_1]


# ---------------------------------------------------------------- Box 5.4 (Handshake) labelled lines


def labelled_lines(pno, plot, ytick_box, xlabel_box, legend_box, ydigits=1):
    """Line chart whose vertices carry printed values; printed values are matched to series per x position."""
    pg = page(pno)
    ya = make_axis(pg, plot, ytick_box, "y")
    xs = {w["text"]: cx(w) for w in pg.words(xlabel_box)}
    xa = Axis([(x, float(t)) for t, x in xs.items()])
    assert xa.resid < 0.05, xa.pairs
    leg = line_legend(pno, legend_box)
    lines = {slug(l["label"]): polyline(pno, plot, l["colour"], xa, ya, xdigits=0, ydigits=ydigits) for l in leg}
    nums = [w for w in pg.words(Box(plot.x0 - 5, plot.top - 15, plot.x1 + 5, plot.bottom)) if is_num(w["text"]) and w["x0"] > plot.x0 - 5]
    rows = []
    for t, x in sorted(xs.items()):
        yr = float(t)
        here = [w for w in nums if abs(cx(w) - x) < 12]
        keys = list(lines)
        meas = {k: next(p[1] for p in lines[k] if p[0] == yr) for k in keys}
        assert len(here) == len(keys), (t, [w["text"] for w in here])
        cost = [[abs(parse_num(w["text"]) - meas[k]) * 10 + abs(ya.inv(meas[k]) - w["bottom"]) * 0.01 for w in here] for k in keys]
        pick = assign(cost)
        vals = {}
        for k, j in zip(keys, pick):
            p = pval(here[j]["text"])
            assert abs(p["v"] - meas[k]) < 0.8, (t, k, p, meas[k])
            vals[k] = {**p, "measured": meas[k]}
        rows.append({"label": t, "values": vals})
    return [{"key": slug(l["label"]), "label": l["label"]} for l in leg], rows


def box_5_4():
    series, rows = labelled_lines(94, Box(140, 470, 565, 715), Box(110, 470, 135, 715), Box(140, 716, 565, 728), Box(130, 740, 570, 770))
    return header(94, "FIGURE B5.4", chapter=5, section="5.3", chart={"kind": "line", "unit": "%", "min": 0, "max": 12, "x": "Class of"},
                  series=series, rows=rows, partner="Handshake", box="Box 5.4")


FIGURES += [box_5_4]


# ---------------------------------------------------------------- Table 5.2, Figure 5.11


def tab_5_2():
    return table_fig(95, "TABLE 5.2", Box(20, 320, 575, 560), "5.3", chapter=5)


def note_codes(note):
    """'0 = Too early ..., 1 = No or limited deployment, ...' -> {'0': 'Too early ...', ...}"""
    out = {}
    for m in re.finditer(r"(\d+)\s*=\s*(.+?)(?=,\s*\d+\s*=|\.$|$)", note):
        out[m.group(1)] = m.group(2).strip()
    return out


def square_grid(pno, box, col_box, row_box):
    """Grid of squares whose area encodes the value; printed values where present.
    Unprinted cells are measured from area, calibrated on the printed cells of the same figure."""
    pg = page(pno)
    sq = [r for r in pg.rects(box) if r["width"] < 45 and abs(r["width"] - r["height"]) < 0.5]
    cols = {w["text"]: cx(w) for w in pg.words(col_box)}
    rows_y = cluster([cy(s) for s in sq], 3)
    labels = {y: text_of([w for w in pg.words(row_box) if abs(cy(w) - y) < 5]) for y in rows_y}
    nums = [w for w in pg.words(box) if is_num(w["text"])]
    cells = []
    for y in rows_y:
        for c, x in cols.items():
            s = [q for q in sq if abs(cx(q) - x) < 4 and abs(cy(q) - y) < 4]
            assert len(s) == 1, (y, c, len(s))
            n = [w for w in nums if abs(cx(w) - x) < 10 and abs(cy(w) - y) < 6]
            cells.append({"y": y, "col": c, "area": s[0]["width"] * s[0]["height"], "printed": n[0]["text"] if n else None,
                          "fill": colour(s[0].get("non_stroking_color"))})
    pr = [(c["area"], parse_num(c["printed"])) for c in cells if c["printed"]]
    k = sum(a * v for a, v in pr) / sum(v * v for a, v in pr)
    worst = max(abs(a / k - v) for a, v in pr)
    assert worst < 1.0, worst
    rows = []
    for y in rows_y:
        vals = {}
        for c in cells:
            if c["y"] != y:
                continue
            m = round(c["area"] / k, 1)
            vals[c["col"]] = {**pval(c["printed"]), "measured": m} if c["printed"] else val(m, "measured", 1)
        rows.append({"label": labels[y], "values": vals})
    return list(cols), rows, round(worst, 2)


def fig_5_11():
    pno = 96
    d = header(pno, "FIGURE 5.11", chapter=5, section="5.3")
    cols, rows, worst = square_grid(pno, Box(140, 120, 460, 300), Box(140, 104, 460, 118), Box(60, 120, 139, 300))
    codes = note_codes(d["note"])
    assert sorted(codes) == cols, (codes, cols)
    d.update(chart={"kind": "square-grid", "unit": "%", "max": 100, "highlight": "Global"},
             series=[{"key": c, "label": codes[c], "code": c} for c in cols], rows=rows,
             method_note=("Square area encodes the share. Cells with no printed value are measured from square area, "
                          "with the scale fitted on the printed cells of this figure (largest deviation on printed cells "
                          f"{worst}pp), and flagged as measured."))
    return d


FIGURES += [tab_5_2, fig_5_11]


# ---------------------------------------------------------------- 5.12 depth of AI deployment by job (strip chart)

DARK_OUTLINE = (0.239, 0.235, 0.231)


def fig_5_12():
    """Only outlined (labelled) dots are kept; light unlabelled dots cannot be tied to a job and are left out."""
    from pdfgeom import label_points

    pno = 97
    pg = page(pno)
    plot = Box(144, 60, 566, 672)
    xa = make_axis(pg, plot, Box(135, 672, 570, 684), "x")
    pts = [{"x": cx(c), "y": cy(c), "d": c["x1"] - c["x0"]} for c in pg.curves(plot)
           if c.get("stroke") and near(colour(c.get("stroking_color")), DARK_OUTLINE)]
    labs = [l for l in text_lines([w for w in pg.words(plot) if not is_num(w["text"])]) if not l["text"].startswith("Average expected")]
    assert len(pts) == len(labs), (len(pts), len(labs))
    fam_lines = text_lines(pg.words(Box(0, 60, 139, 672)), gap=6)
    # two-line family labels: merge lines closer than 12pt
    fams = []
    for ln in sorted(fam_lines, key=lambda l: l["top"]):
        if fams and ln["top"] - fams[-1]["bottom"] < 4:
            fams[-1] = {"text": fams[-1]["text"] + " " + ln["text"], "top": fams[-1]["top"], "bottom": ln["bottom"],
                        "y": (fams[-1]["top"] + ln["bottom"]) / 2}
        else:
            fams.append(dict(ln))
    grid_y = sorted({round(l["top"], 1) for l in pg.lines(plot) if l["x1"] - l["x0"] > 300})
    rows = []
    for lab, p, c in label_points(pts, labs, max_cost=16):
        gy = min(grid_y, key=lambda g: abs(g - p["y"]))
        fam = min(fams, key=lambda f: abs(f["y"] - gy))
        assert abs(fam["y"] - gy) < 8, (lab["text"], fam, gy)
        rows.append({"label": lab["text"], "group": fam["text"], "values": {"x": val(xa(p["x"]), "measured", 2)}, "_y": gy})
    rows.sort(key=lambda r: (r["_y"], r["values"]["x"]["v"]))
    for r in rows:
        r.pop("_y")
    groups = [f["text"] for f in fams]
    return header(pno, "FIGURE 5.12", chapter=5, section="5.3",
                  chart={"kind": "strip", "unit": "", "min": 2.0, "max": 4.0, "x_label": "Average expected depth of AI deployment, 2032",
                         "group_key": "group"},
                  series=[{"key": "x", "label": "Average expected depth of AI deployment, 2032"}], groups=groups, rows=rows,
                  method_note=("Positions are measured on the x-axis and flagged as measured. Only the labelled roles are included: "
                               "the unlabelled dots cannot be tied to a role. Bubble size (current employment) is not reproduced."))


FIGURES += [fig_5_12]


# ---------------------------------------------------------------- 5.13 strategies for productivity gains


def fig_5_13():
    pno = 98
    leg = legend_items(pno, Box(140, 452, 570, 468))
    ser = {slug(l["label"]): l["colour"] for l in leg}
    rows, _ = hbars(pno, Box(140, 315, 565, 425), Box(0, 315, 139, 425), ser, tick_box=Box(130, 433, 570, 445))
    out = []
    for r in rows:
        (k, v), = r["values"].items()
        assert v["src"] == "printed"
        out.append({"label": r["label"], "category": next(l["label"] for l in leg if slug(l["label"]) == k), "values": {"share": v}})
    assert len(out) == 9
    return header(pno, "FIGURE 5.13", chapter=5, section="5.3",
                  chart={"kind": "bar", "unit": "%", "max": 50, "category_key": "category", "categories": [l["label"] for l in leg]},
                  series=[{"key": "share", "label": "Share of employers"}], rows=out)


# ---------------------------------------------------------------- 5.14 AI-related workforce risks (2x2 panels)


def vbar_panels(pno, panels, cat_box_h=18):
    """Small panels of vertical bars with printed values and category labels under each bar."""
    pg = page(pno)
    series, rows = None, []
    for title_box, plot in panels:
        title = text_of(pg.words(title_box))
        bars = sorted([r for r in pg.rects(plot) if r["width"] < 60 and not near(colour(r.get("non_stroking_color")), WHITE)], key=lambda r: r["x0"])
        nums = [w for w in pg.words(Box(plot.x0, plot.top - 12, plot.x1, plot.bottom)) if is_num(w["text"])]
        cats = pg.words(Box(plot.x0, plot.bottom + 1, plot.x1, plot.bottom + cat_box_h))
        vals, ser = {}, []
        for b in bars:
            n = [w for w in nums if abs(cx(w) - cx(b)) < (b["width"] / 2) and 0 <= b["top"] - w["bottom"] < 8]
            assert len(n) == 1, (title, cx(b), [w["text"] for w in n])
            lab = text_of(sorted([w for w in cats if b["x0"] - 6 <= cx(w) <= b["x1"] + 6], key=lambda w: (round(w["top"]), w["x0"])))
            ser.append({"key": slug(lab), "label": lab, "colour": colour(b.get("non_stroking_color"))})
            vals[slug(lab)] = pval(n[0]["text"])
        if series is None:
            series = ser
        assert [s["key"] for s in ser] == [s["key"] for s in series], (title, ser)
        rows.append({"label": title, "values": vals})
    return [{"key": s["key"], "label": s["label"]} for s in series], rows


def fig_5_14():
    pno = 99
    panels = [(Box(140, 268, 350, 280), Box(150, 282, 340, 398)), (Box(355, 268, 570, 280), Box(365, 282, 560, 398)),
              (Box(140, 429, 350, 441), Box(150, 443, 340, 559)), (Box(355, 429, 570, 441), Box(365, 443, 560, 559))]
    series, rows = vbar_panels(pno, panels)
    return header(pno, "FIGURE 5.14", chapter=5, section="5.3",
                  chart={"kind": "grouped-columns", "unit": "%", "max": 60, "panels": True}, series=series, rows=rows)


FIGURES += [fig_5_13, fig_5_14]


# ---------------------------------------------------------------- 5.15 recognition vs mitigation by industry (4 panels)

TEXT_5_15 = {
    ("Accountability and governance gaps", "Water and Waste Management"): ({"x": 60, "y": 20}, "text p.99"),
    ("Workforce skill erosion", "Electricity"): ({"x": 71, "y": 14}, "text p.99"),
}


def fig_5_15():
    """Only the outlined, labelled industries are kept; unlabelled dots cannot be tied to an industry."""
    from pdfgeom import label_points

    pno = 100
    pg = page(pno)
    leg = []
    for c in sorted([c for c in pg.curves(Box(140, 405, 300, 425)) if c.get("fill")], key=lambda c: c["x0"]):
        nxt = [d["x0"] for d in pg.curves(Box(140, 405, 300, 425)) if d["x0"] > c["x1"] + 2]
        x_end = min(nxt) if nxt else 1e9
        leg.append({"label": text_of([w for w in pg.words(Box(c["x1"], 405, x_end, 425))]), "colour": colour(c.get("non_stroking_color"))})
    assert [l["label"] for l in leg] == ["Action gap", "Active mitigation"], leg
    # (title box, plot box, x tick box); y ticks are printed on the left panels only and shared across each row
    panels = [
        (Box(140, 84, 350, 96), Box(144, 98, 345, 214), Box(135, 215, 350, 226), Box(115, 98, 133, 214)),
        (Box(355, 84, 570, 96), Box(360, 98, 562, 214), Box(350, 215, 565, 226), Box(115, 98, 133, 214)),
        (Box(140, 245, 350, 257), Box(144, 259, 345, 376), Box(135, 376, 350, 387), Box(115, 259, 133, 376)),
        (Box(355, 245, 570, 257), Box(360, 259, 562, 376), Box(350, 376, 565, 387), Box(115, 259, 133, 376)),
    ]
    rows = []
    for tb, plot, xt, yt in panels:
        title = text_of(pg.words(tb))
        xa = make_axis(pg, plot, xt, "x")
        # y axis: tick labels sit left of the left panel; gridlines are found in the left panel of the same row
        ya = make_axis(pg, Box(144, plot.top, 345, plot.bottom), yt, "y")
        pts = [{"x": cx(c), "y": cy(c), "fill": colour(c.get("non_stroking_color"))} for c in pg.curves(plot)
               if c.get("stroke") and near(colour(c.get("stroking_color")), DARK_OUTLINE)]
        labs = text_lines([w for w in pg.words(plot) if not is_num(w["text"])])
        assert len(pts) == len(labs), (title, len(pts), [l["text"] for l in labs])
        for lab, p, _ in label_points(pts, labs, max_cost=16):
            ent = match_industry(lab["text"])
            assert ent, lab["text"]
            cat = next(l["label"] for l in leg if near(l["colour"], p["fill"], 0.03))
            vx, vy = val(xa(p["x"]), "measured"), val(ya(p["y"]), "measured")
            tv = TEXT_5_15.get((title, lab["text"]))
            if tv:
                assert abs(tv[0]["x"] - vx["v"]) < 1.5 and abs(tv[0]["y"] - vy["v"]) < 1.5, (title, lab["text"], vx, vy)
                vx = val(tv[0]["x"], "printed", measured=vx["v"], where=tv[1])
                vy = val(tv[0]["y"], "printed", measured=vy["v"], where=tv[1])
            rows.append({"label": lab["text"], "entity": ent, "panel": title, "category": cat, "values": {"x": vx, "y": vy}})
    assert len(rows) == 14, len(rows)
    return header(pno, "FIGURE 5.15", chapter=5, section="5.3",
                  chart={"kind": "scatter", "panels": True, "unit": "%", "x": {"label": "Employers observing the risk but not yet addressing it (%)", "min": 20, "max": 70},
                         "y": {"label": "Employers actively mitigating the risk (%)", "min": 20, "max": 60}, "diagonal": True,
                         "category_key": "category", "categories": [l["label"] for l in leg]},
                  series=[{"key": "x", "label": "Observing, not yet addressing (%)"}, {"key": "y", "label": "Actively mitigating (%)"}],
                  rows=rows,
                  method_note=("Positions are measured on the axes and flagged as measured, except where the report text states the values. "
                               "Only the labelled industries are included: the unlabelled dots cannot be tied to an industry."))


FIGURES += [fig_5_15]


# ---------------------------------------------------------------- Box 5.1 (Workhuman), Box 5.2 (ADP)


def box_5_1():
    pno = 81
    rows, xa, ya = labelled_scatter(pno, Box(142, 95, 563, 325), Box(135, 336, 570, 348), Box(110, 95, 135, 338), max_d=40,
                                    entity=match_industry, xdrop=True)
    assert len(rows) == 7 and all(r["entity"] for r in rows), rows
    # cross-check: x is the share expecting expansion, i.e. the two "increase" segments of Figure 5.1
    f51 = {r.get("entity"): r for r in fig_5_1()["rows"]}
    for r in rows:
        v = f51[r["entity"]]["values"]
        exp = v["increase-moderately"]["v"] + v["increase-significantly"]["v"]
        assert abs(exp - r["values"]["x"]["v"]) <= 1.5, (r["label"], exp, r["values"]["x"])
        r.pop("_p", None)
    return header(pno, "FIGURE B5.1", chapter=5, section="5.1",
                  chart={"kind": "scatter", "unit": "%", "x": {"label": "Employers expecting workforce expansion through 2032 (%)", "min": 35, "max": 60},
                         "y": {"label": "Recognition messages containing work-design strain language (%)", "min": 10, "max": 18}},
                  series=[{"key": "x", "label": "Employers expecting workforce expansion through 2032 (%)"},
                          {"key": "y", "label": "Recognition messages containing work-design strain language (%)"}],
                  rows=rows, partner="Workhuman", box="Box 5.1",
                  method_note=("Positions are measured on the axes and flagged as measured. Bubble size (number of recognition messages) "
                               "and the unlabelled dotted reference lines are not reproduced."))


# ranks stated in the text of Box 5.2 (p.87) and the text that follows it (p.88): practice -> (employee, employer)
TEXT_B5_2 = {
    "Providing effective reskilling and upskilling": ((4, 2), "text p.87"),
    "Improving talent progression and promotion processes": ((5, 1), "text p.87"),
    "Offering higher wages": ((1, 4), "text p.87"),
    "Improving working hours and overtime policies": ((3, 7), "text p.87"),
    "Supporting employee health and well-being": ((2, 3), "text p.87"),
    "Tapping into diverse talent pools": ((15, 5), "text p.88"),
    "Improving safety in the workplace": ((7, 12), "text p.88"),
    "Supporting workers with caregiving responsibilities": ((8, 10), "text p.88"),
    "Offering more remote and hybrid work opportunities within countries": ((6, 6), "text p.88"),
    "Offering more remote work across national borders": ((9, 9), "text p.88"),
}


def box_5_2():
    from part1_ch4 import dots_by_colour

    pno = 87
    pg = page(pno)
    plot = Box(140, 310, 565, 545)
    cols = {"employee": (0.322, 0.569, 1.0), "employer": (0.176, 0.337, 0.639)}
    dots = dots_by_colour(pg, plot, cols, d=(6.5, 7.5))
    assert len(dots["employee"]) == len(dots["employer"]) == 14, {k: len(v) for k, v in dots.items()}
    xa = Axis([(cx(w), parse_num(w["text"])) for w in pg.words(Box(135, 545, 570, 560)) if is_num(w["text"])])
    assert xa.resid < 0.3, xa.pairs
    row_ys = sorted({round(y, 1) for _, y in dots["employer"]})
    from pdfgeom import labels_for_rows
    labels = labels_for_rows(pg.words(Box(0, 310, 139, 545)), row_ys)
    f56 = [r["label"] for r in fig_5_6()["rows"]]
    rows = []
    for y in row_ys:
        lab = labels[y]
        vals = {}
        for k in cols:
            (x, _), = [p for p in dots[k] if abs(p[1] - y) < 1]
            m = xa(x)
            assert abs(m - round(m)) < 0.3, (lab, k, m)
            vals[k] = val(round(m), "measured", 0)
        tv = TEXT_B5_2.get(lab)
        if tv:
            for k, t in zip(("employee", "employer"), tv[0]):
                assert t == vals[k]["v"], (lab, k, t, vals[k])
                vals[k] = val(t, "printed", measured=vals[k]["v"], where=tv[1])
        # the employer rank is the practice's position in Figure 5.6 (same survey question)
        assert f56.index(lab) + 1 == vals["employer"]["v"], (lab, f56.index(lab) + 1, vals["employer"])
        rows.append({"label": lab, "values": vals})
    return header(pno, "FIGURE B5.2", chapter=5, section="5.2",
                  chart={"kind": "dumbbell", "unit": "rank", "min": 1, "max": 16, "reverse": False},
                  series=[{"key": "employee", "label": "Employee perspective"}, {"key": "employer", "label": "Employer perspective"}],
                  rows=rows, partner="ADP", box="Box 5.2",
                  method_note=("Ranks are read from dot positions on the rank axis (each lands within 0.3 of a whole rank) and flagged as "
                               "measured, except where the report text states the rank."))


FIGURES += [box_5_1, box_5_2]


# ---------------------------------------------------------------- Annex Table A1 (industry clusters)


def tab_a1():
    """Two-column table running from p.108 onto p.109. The letter-spaced label defeats figure_header, so the title is read directly."""
    rows, cluster = [], None
    parts = [(108, Box(20, 610, 575, 790)), (109, Box(20, 45, 575, 470))]
    for pno, box in parts:
        pg = page(pno)
        for ln in sorted(text_lines(pg.words(box), gap=8), key=lambda l: (round(l["top"]), l["x0"])):
            if ln["x0"] < 290:
                cluster = ln["text"]
            else:
                rows.append({"label": ln["text"], "cluster": cluster, "entity": match_industry(ln["text"])})
    for r in rows:
        assert r["entity"], r
    assert len(rows) == 28 and len({r["entity"] for r in rows}) == 28, len(rows)
    pg = page(108)
    title = text_of([w for w in pg.words(Box(140, 568, 575, 582))])
    head = [text_of(pg.words(Box(20, 596, 290, 608))), text_of(pg.words(Box(290, 596, 575, 608)))]
    assert title == "Taxonomy of industry categories" and head == ["Industry cluster", "Industry"], (title, head)
    return {"id": "tab-a1", "ref": "Table A1", "page": 108, "title": title, "subtitle": "", "source": "", "note": "",
            "chapter": "annex", "section": "Annex", "chart": {"kind": "table"},
            "columns": [{"key": "cluster", "label": head[0]}, {"key": "label", "label": head[1]}],
            "rows": rows, "pages": [108, 109]}


FIGURES += [tab_a1]


if __name__ == "__main__":
    import json
    import sys

    want = set(sys.argv[1:])
    for f in FIGURES:
        if want and f.__name__ not in want:
            continue
        d = f()
        print("==", d["ref"], "p", d["page"], "|", d["title"])
        print("   ", d["subtitle"][:120])
        if d.get("note"):
            print("    note:", d["note"][:160])
        for r in d.get("rows", [])[:60]:
            vs = r.get("values") or {}
            print("   ", (r.get("label") or "")[:60].ljust(60), {k: (v["v"], v["src"][0]) if isinstance(v, dict) and "v" in v else v for k, v in vs.items()},
                  {k: r[k] for k in r if k not in ("label", "values", "_segs")})
