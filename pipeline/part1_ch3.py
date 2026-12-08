"""Part I, Chapter 3: Skills outlook."""
from __future__ import annotations

from charts import Axis, Box, cluster, hbars, heat_cells, is_num, make_axis, pval, strip
from colourscale import StopScale, shading_stops
from entities import SKILL_CATEGORIES, SKILL_COLOURS, match_industry, match_region, match_skill
from part1_ch12 import column, header
from pdfgeom import circle_centres, colour, cx, cy, gridlines, labels_for_rows, near, page, parse_num, text_of, val

CAT_SERIES = {k: v for k, v in SKILL_COLOURS.items()}
CAT_ORDER = ["business", "energy", "human", "maker", "tech"]


def _seg_value(nums, seg, pad=1.0):
    """Printed number drawn inside a bar segment."""
    inside = [w for w in nums if seg["x0"] - pad <= cx(w) <= seg["x1"] + pad and seg["top"] - pad <= cy(w) <= seg["bottom"] + pad]
    return inside[0]["text"] if inside else None


def skill_row(label, values, cat=None):
    row = {"label": label, "entity": match_skill(label), "values": values}
    if cat:
        row["group"] = SKILL_CATEGORIES[cat]
    return row


# ---------------------------------------------------------------- 3.1


def fig_3_1():
    pg = page(35)
    plot = Box(142, 426, 561, 658)
    ser = {"change": (0.322, 0.569, 1.0), "remain": (0.149, 0.29, 0.6)}
    nums = [w for w in pg.words(plot) if is_num(w["text"])]
    years = sorted([(cx(w), w["text"]) for w in pg.words(Box(140, 663, 565, 675))])
    cols = {}
    for r in pg.rects(plot):
        for k, c in ser.items():
            if near(colour(r.get("non_stroking_color")), c):
                t = _seg_value(nums, r)
                assert t, ("3.1 missing value", r["x0"])
                year = min(years, key=lambda y: abs(y[0] - cx(r)))[1]
                cols.setdefault(year, {})[k] = pval(t)
    rows = [{"label": y, "values": cols[y]} for _, y in years]
    return header(35, "FIGURE 3.1", chapter=3, section="3.1", chart={"kind": "stacked-columns", "unit": "%", "max": 100},
                  series=[{"key": "remain", "label": "Core skills which will remain the same in the next five years"},
                          {"key": "change", "label": "Core skills which will change in the next five years"}],
                  axis_label="Survey year", rows=rows)


# ---------------------------------------------------------------- 3.3 / 3.10


def _cat_bars(pno, label, plot, label_box, tick_box, section, unit_max):
    rows, ax = hbars(pno, plot, label_box, CAT_SERIES, tick_box=tick_box)
    out = []
    for r in rows:
        cat = next(iter(r["values"]))
        out.append(skill_row(r["label"], {"share": r["values"][cat]}, cat))
    return out


def fig_3_3():
    rows = _cat_bars(37, "FIGURE 3.3", Box(140, 82, 562, 480), Box(0, 82, 139, 480), Box(130, 490, 570, 502), "3.2", 60)
    return header(37, "FIGURE 3.3", chapter=3, section="3.2", chart={"kind": "bar", "unit": "%", "max": 60},
                  series=[{"key": "share", "label": "Share of surveyed employers"}], groups=[SKILL_CATEGORIES[c] for c in CAT_ORDER], rows=rows)


def fig_3_10():
    pg = page(50)
    hg = [round(cy(w)) for w in pg.words(Box(130, 60, 570, 600)) if w["text"] in ("0%", "35%")]
    tick_y = max(hg)
    rows = _cat_bars(50, "FIGURE 3.10", Box(140, 82, 562, tick_y - 8), Box(0, 82, 139, tick_y - 8), Box(130, tick_y - 6, 570, tick_y + 6), "3.4", 35)
    return header(50, "FIGURE 3.10", chapter=3, section="3.4", chart={"kind": "bar", "unit": "%", "max": 35},
                  series=[{"key": "share", "label": "Share of surveyed employers"}], groups=[SKILL_CATEGORIES[c] for c in CAT_ORDER], rows=rows)


# ---------------------------------------------------------------- 3.5


def fig_3_5():
    pg = page(41)
    plot = Box(142, 417, 561, 647)
    bars = sorted([r for r in pg.rects(plot) if near(colour(r.get("non_stroking_color")), (0.498, 0.51, 0.541)) and r["width"] > 4], key=cx)
    nums = [w for w in pg.tokens(Box(142, 420, 561, 645)) if is_num(w["text"])]
    squares = [r for r in pg.rects(Box(140, 650, 565, 712)) if 4 < r["width"] < 10]
    row_ys = cluster([cy(s) for s in squares], 2)
    assert len(row_ys) == 5, row_ys
    rows = []
    for b in bars:
        w = min(nums, key=lambda w: abs(cx(w) - cx(b)) + abs(w["bottom"] - b["top"]))
        assert abs(cx(w) - cx(b)) < 5, b
        combo = []
        for cat, ry in zip(CAT_ORDER, row_ys):
            sq = [s for s in squares if abs(cx(s) - cx(b)) < 4 and abs(cy(s) - ry) < 2]
            assert sq, (cat, cx(b))
            if near(colour(sq[0].get("non_stroking_color")), SKILL_COLOURS[cat], 0.03):
                combo.append(SKILL_CATEGORIES[cat])
            else:
                assert near(colour(sq[0].get("non_stroking_color")), (0.804, 0.804, 0.804), 0.03)
        rows.append({"label": " + ".join(combo), "categories": combo, "values": {"share": pval(w["text"])}})
    return header(41, "FIGURE 3.5", chapter=3, section="3.2", chart={"kind": "combo-columns", "unit": "%", "max": 40, "matrix": [SKILL_CATEGORIES[c] for c in CAT_ORDER]},
                  series=[{"key": "share", "label": "Share of surveyed employers"}], rows=rows)


# ---------------------------------------------------------------- 3.6


def fig_3_6():
    pg = page(43)
    ser = {"decreasing": (0.082, 0.184, 0.4), "stable": (0.275, 0.49, 0.878), "increasing": (0.592, 0.741, 1.0)}
    plot = Box(140, 355, 515, 752)
    rows, ax = hbars(43, plot, Box(0, 355, 139, 752), ser, value_box=Box(140, 355, 515, 752))
    ys = [r["y"] for r in rows]
    net = column(43, Box(516, 355, 590, 752), ys)
    out = []
    for r in rows:
        v = {}
        for k in ("decreasing", "stable", "increasing"):
            assert r["values"].get(k, {}).get("src") == "printed", (r["label"], k, r["values"])
            v[k] = r["values"][k]
        if r["y"] in net:
            v["net"] = pval(net[r["y"]])
        out.append(skill_row(r["label"], v))
    return header(43, "FIGURE 3.6", chapter=3, section="3.3", chart={"kind": "stacked-bar", "unit": "%", "max": 100, "columns": ["net"]},
                  series=[{"key": "decreasing", "label": "Decreasing"}, {"key": "stable", "label": "Stable"}, {"key": "increasing", "label": "Increasing"},
                          {"key": "net", "label": "Net increase", "column": True}], rows=out)


# ---------------------------------------------------------------- 3.14


def fig_3_14():
    pg = page(57)
    ws = pg.words(Box(130, 300, 570, 800))
    zero = [w for w in ws if w["text"] == "100%"]
    tick_y = cy(zero[0])
    plot = Box(140, 320, 562, tick_y - 6)
    rows, ax = hbars(57, plot, Box(0, 320, 139, tick_y - 6), {"industry": (0.176, 0.337, 0.639), "global": (0.459, 0.655, 1.0)}, tick_box=Box(130, tick_y - 6, 570, tick_y + 6))
    out = []
    for r in rows:
        k = next(iter(r["values"]))
        row = {"label": r["label"], "values": {"share": r["values"][k]}}
        if k == "industry":
            row["entity"] = match_industry(r["label"])
        else:
            row["highlight"] = True
        out.append(row)
    return header(57, "FIGURE 3.14", chapter=3, section="3.5", chart={"kind": "bar", "unit": "%", "max": 100},
                  series=[{"key": "share", "label": "Share of workforce"}], rows=out)


# ---------------------------------------------------------------- heatmaps

from entities import INDUSTRY_BY_NUMBER, industry_entities  # noqa: E402
from pdfgeom import slug  # noqa: E402


def _col_headers(pg, box, cols):
    """Multi-line column header text, grouped by nearest column centre."""
    pitch = (cols[-1] - cols[0]) / max(1, len(cols) - 1)
    groups = {c: [] for c in cols}
    for w in pg.words(box):
        c = min(cols, key=lambda c: abs(c - cx(w)))
        if abs(c - cx(w)) < pitch / 2:
            groups[c].append(w)
    return [text_of(groups[c]) for c in cols]


def heatmap(pno, grid, row_box, legend, col_labels=None, col_header_box=None, row_entity=match_skill, col_entity=None,
            text_values=None, max_w=60, digits=1):
    """Heatmap with printed cells where printed, else the value read from the cell colour.

    legend: {stop_index: printed legend value}; the printed legend values are checked against the page.
    text_values: {(row_entity, col_entity): (value, where)} values stated in the body text, which win.
    """
    pg = page(pno)
    cells = [c for c in heat_cells(pno, grid) if c["x1"] - c["x0"] < max_w]
    rows = cluster([c["y"] for c in cells], 2)
    cols = cluster([c["x"] for c in cells], 2)
    bottom = max(c["bottom"] for c in cells)
    printed_legend = [parse_num(w["text"]) for w in pg.words(Box(130, bottom + 2, 400, bottom + 60)) if is_num(w["text"])]
    for v in legend.values():
        assert any(abs(v - p) < 1e-6 for p in printed_legend), (pno, legend, printed_legend)
    scale = StopScale(shading_stops(pno), legend)
    rlabels = labels_for_rows(pg.words(row_box), rows)
    if col_labels is None:
        col_labels = _col_headers(pg, col_header_box, cols)
    assert len(col_labels) == len(cols), (pno, len(col_labels), len(cols))
    columns = []
    for lab in col_labels:
        ent = col_entity(lab) if col_entity else None
        columns.append({"key": ent or slug(lab), "label": lab, **({"entity": ent} if ent else {})})
    text_values = text_values or {}
    used_text = set()
    out = []
    for y in rows:
        lab = rlabels.get(y, "")
        rent = row_entity(lab) if row_entity else None
        vals = {}
        for x, col in zip(cols, columns):
            hit = [c for c in cells if abs(c["x"] - x) < 2 and abs(c["y"] - y) < 2]
            if not hit:
                continue
            c = hit[0]
            if c["printed"]:
                vals[col["key"]] = pval(c["printed"])
                continue
            v, dist = scale.invert(tuple(c["raw_fill"]))
            assert dist < 0.02, (pno, lab, col["label"], dist)
            tv = text_values.get((rent, col.get("entity")))
            if tv:
                vals[col["key"]] = val(tv[0], "printed", measured=round(v, 1), where=tv[1])
                used_text.add((rent, col.get("entity")))
            else:
                vals[col["key"]] = val(v, "colour", digits)
        row = {"label": lab, "values": vals}
        if rent:
            row["entity"] = rent
        out.append(row)
    missing = set(text_values) - used_text
    assert not missing, (pno, missing)
    return columns, out, scale


def _ind_col(n):
    return "industry:" + slug(INDUSTRY_BY_NUMBER[int(n)])


IND_LABELS = [str(i) for i in range(1, 29)]


def _ind_columns(columns):
    for c, n in zip(columns, IND_LABELS):
        c["label"] = INDUSTRY_BY_NUMBER[int(n)]
        c["number"] = int(n)
    return columns


def _sk(name):
    return match_skill(name)


def _in(name):
    return match_industry(name)


TEXT_3_4 = {
    (_sk("AI, automation and data application"), _in("Telecommunications")): (74, "text p.37"),
    (_sk("AI literacy"), _in("Telecommunications")): (68, "text p.37"),
    (_sk("Collaboration"), _in("Aviation")): (66, "text p.38"),
    (_sk("Agility, flexibility and resilience"), _in("Aviation")): (62, "text p.38"),
    (_sk("Leadership and social influence"), _in("Aviation")): (45, "text p.38"),
    (_sk("Leadership and social influence"), _in("Chemicals")): (57, "text p.38"),
    (_sk("Analytical and systems thinking"), _in("Chemicals")): (57, "text p.38"),
    (_sk("Constructing and installing"), _in("Real estate")): (26, "text p.38"),
    (_sk("Constructing and installing"), _in("Engineering, construction and built environment")): (23, "text p.38"),
    (_sk("Handling and processing material resources"), _in("Aerospace and defense")): (22, "text p.38"),
    (_sk("Handling and processing material resources"), _in("Mining and metals")): (21, "text p.38"),
    (_sk("Energy and utilities management"), _in("Electricity")): (35, "text p.38"),
    (_sk("Energy and utilities management"), _in("Energy technology")): (21, "text p.38"),
    (_sk("Assisting and caring"), _in("Care, personal and social services")): (26, "text p.38"),
    (_sk("Assisting and caring"), _in("Healthcare")): (22, "text p.38"),
}

TEXT_3_8 = {
    (_sk("AI, automation and data application"), _in("Telecommunications")): (93, "text p.45"),
    (_sk("AI literacy"), _in("Telecommunications")): (90, "text p.45"),
    (_sk("AI literacy"), _in("Aerospace and defense")): (90, "text p.45"),
    (_sk("Programming"), _in("Aerospace and defense")): (-21, "text p.45"),
}

TEXT_3_12 = {
    (_sk("AI, automation and data application"), _in("Telecommunications")): (54, "text p.51"),
    (_sk("AI literacy"), _in("Telecommunications")): (46, "text p.51"),
    (_sk("AI, automation and data application"), _in("Mining and metals")): (46, "text p.51"),
    (_sk("AI literacy"), _in("Mining and metals")): (57, "text p.51"),
}


def _industry_heatmap(pno, label, legend, section, text_values, row_labels_from=None, unit="%", scale_kind="sequential"):
    grid = Box(140, 100, 565, 600)
    row_box = Box(0, 100, 139, 600)
    if row_labels_from:
        # Row labels on this page are drawn as outlines, not text; the rows are in the same
        # alphabetical order as the identically structured figure on page `row_labels_from`.
        src_pg = page(row_labels_from)
        cells = [c for c in heat_cells(row_labels_from, grid) if c["x1"] - c["x0"] < 60]
        src_rows = cluster([c["y"] for c in cells], 2)
        src_labels = labels_for_rows(src_pg.words(row_box), src_rows)
        names = [src_labels[y] for y in src_rows]
        it = iter(names)
        row_entity = lambda _lab: None  # noqa: E731
        columns, rows, scale = heatmap(pno, grid, row_box, legend, col_labels=IND_LABELS, col_entity=_ind_col, row_entity=None)
        assert len(rows) == len(names)
        for r, n in zip(rows, names):
            r["label"] = n
            r["entity"] = match_skill(n)
            r["label_note"] = f"Row labels are drawn as images in the PDF; taken in order from the identical skill list in the figure on p.{row_labels_from}."
        # apply text values now that rows have entities
        for r in rows:
            for c in columns:
                tv = text_values.get((r["entity"], c.get("entity")))
                if tv:
                    m = r["values"][c["key"]]
                    r["values"][c["key"]] = val(tv[0], "printed", measured=m["v"], where=tv[1])
    else:
        columns, rows, scale = heatmap(pno, grid, row_box, legend, col_labels=IND_LABELS, col_entity=_ind_col, text_values=text_values)
    columns = _ind_columns(columns)
    lo, hi = min(legend.values()), max(legend.values())
    return header(pno, label, chapter=3, section=section,
                  chart={"kind": "heatmap", "unit": unit, "min": lo, "max": hi, "scale": scale_kind, "legend": sorted(legend.values())},
                  columns=columns, rows=rows)


def fig_3_4():
    return _industry_heatmap(40, "FIGURE 3.4", {0: 0, 10: 74}, "3.2", TEXT_3_4, row_labels_from=52)


def fig_3_8():
    return _industry_heatmap(46, "FIGURE 3.8", {0: -23, 5: 0, 10: 93}, "3.3", TEXT_3_8, scale_kind="diverging")


def fig_3_12():
    return _industry_heatmap(52, "FIGURE 3.12", {0: 0, 10: 57}, "3.4", TEXT_3_12)


def _region_heatmap(pno, label, legend, section, scale_kind):
    pg = page(pno)
    grid = Box(140, 100, 565, 560)
    cells = [c for c in heat_cells(pno, grid) if c["x1"] - c["x0"] < 60]
    top = min(c["top"] for c in cells)
    columns, rows, scale = heatmap(pno, grid, Box(0, top - 1, 139, 560), legend, col_header_box=Box(140, top - 40, 565, top - 1), col_entity=match_region)
    assert all(c.get("entity") for c in columns), [c["label"] for c in columns]
    lo, hi = min(legend.values()), max(legend.values())
    return header(pno, label, chapter=3, section=section,
                  chart={"kind": "heatmap", "unit": "%", "min": lo, "max": hi, "scale": scale_kind, "legend": sorted(legend.values())},
                  columns=columns, rows=rows)


def fig_3_7():
    return _region_heatmap(45, "FIGURE 3.7", {0: -21, 5: 0, 10: 88}, "3.3", "diverging")


def fig_3_11():
    return _region_heatmap(51, "FIGURE 3.11", {0: 0, 10: 48}, "3.4", "sequential")


def box_3_5():
    pno = 63
    grid = Box(140, 100, 565, 430)
    cells = [c for c in heat_cells(pno, grid) if c["x1"] - c["x0"] < 60]
    top = min(c["top"] for c in cells)
    columns, rows, scale = heatmap(pno, grid, Box(0, top - 1, 139, 430), {0: 0.70, 5: 1.05, 10: 1.40},
                                   col_header_box=Box(140, top - 45, 565, top - 1), col_entity=match_skill, row_entity=None, digits=2)
    return header(pno, "FIGURE B3.5", chapter=3, section="3.6", box="BOX 3.6", partner="BetterUp",
                  chart={"kind": "heatmap", "unit": "odds ratio", "min": 0.70, "max": 1.40, "mid": 1.0, "scale": "diverging", "legend": [0.70, 1.05, 1.40]},
                  columns=columns, rows=rows)


FIGURES = [fig_3_1, fig_3_3, fig_3_4, fig_3_5, fig_3_6, fig_3_7, fig_3_8, fig_3_10, fig_3_11, fig_3_12, fig_3_14, box_3_5]

# ---------------------------------------------------------------- 3.9 radar archetypes

RADAR_AXES = {"Technology": "tech", "Human": "human", "Energy": "energy", "Business": "business", "Maker": "maker"}


def _radar_page(pno, y0, y1):
    import math

    from radar import dedup_chars, rotated_tokens

    pg = page(pno)
    words = pg.words(Box(0, y0, 600, y1))
    # archetype headers: 7pt lines in the figure area
    hdr_words = [w for w in words if abs(w["size"] - 7.0) < 0.2]
    lines = {}
    for w in hdr_words:
        k = round(cy(w))
        lines.setdefault(k, []).append(w)
    headers = []
    for k, ws in lines.items():
        ws = sorted(ws, key=lambda w: w["x0"])
        segs = [[ws[0]]]
        for w in ws[1:]:
            if w["x0"] - segs[-1][-1]["x1"] > 20:
                segs.append([w])
            else:
                segs[-1].append(w)
        for sg in segs:
            t = text_of(sg)
            if t.startswith("Average"):
                continue
            headers.append({"text": t, "x0": sg[0]["x0"], "y": k})
    chs = dedup_chars([c for c in pg.p.chars if y0 < c["top"] < y1 and c["size"] < 6])
    toks = rotated_tokens(chs)
    techs = [t for t in toks if t["text"] == "Technology"]
    out = []
    for tt in techs:
        # centre: concentric circles below the Technology label
        circ = [c for c in pg.curves(Box(tt["x"] - 50, tt["y"], tt["x"] + 50, tt["y"] + 85)) if abs((c["x1"] - c["x0"]) - (c["bottom"] - c["top"])) < 1.5 and c["x1"] - c["x0"] > 20]
        big = max(circ, key=lambda c: c["x1"] - c["x0"])
        ox, oy = cx(big), cy(big)
        R = (big["x1"] - big["x0"]) / 2
        near_toks = [t for t in toks if math.hypot(t["x"] - ox, t["y"] - oy) < R + 14]
        labels = {t["text"]: t for t in near_toks if t["text"] in RADAR_AXES}
        assert len(labels) == 5, (pno, tt, list(labels))
        ang = {k: math.atan2(t["y"] - oy, t["x"] - ox) for k, t in labels.items()}
        vals = {}
        for t in near_toks:
            if not is_num(t["text"]):
                continue
            a = math.atan2(t["y"] - oy, t["x"] - ox)
            k = min(ang, key=lambda k: abs(math.atan2(math.sin(a - ang[k]), math.cos(a - ang[k]))))
            assert k not in vals, (pno, k, t["text"])
            vals[k] = pval(t["text"])
        assert len(vals) == 5, (pno, vals)
        # industry title above the radar
        tw = [w for w in words if abs(w["size"] - 5.0) < 0.15 and tt["y"] - 22 < cy(w) < tt["y"] - 4 and abs(cx(w) - ox) < 48]
        title = text_of(sorted(tw, key=lambda w: (round(w["top"]), w["x0"])))
        cand = [h for h in headers if h["y"] < tt["y"] and h["x0"] <= ox - 30]
        grp = max(cand, key=lambda h: (h["y"], h["x0"]))["text"]
        out.append({"label": title, "entity": match_industry(title), "group": grp, "_pos": (round(oy), ox),
                    "values": {RADAR_AXES[k]: v for k, v in vals.items()}})
    return out


def fig_3_9():
    rows = _radar_page(47, 200, 650) + _radar_page(48, 95, 530)
    for r in rows:
        r.pop("_pos")
    assert len(rows) == 28, len(rows)
    missing = [r["label"] for r in rows if not r["entity"]]
    assert not missing, missing
    groups = []
    for r in rows:
        if r["group"] not in groups:
            groups.append(r["group"])
    d = header(47, "FIGURE 3.9", chapter=3, section="3.3", pages=[47, 48],
               chart={"kind": "radar", "unit": "pp", "axes": [{"key": v, "label": k, "category": SKILL_CATEGORIES[v]} for k, v in RADAR_AXES.items()]},
               groups=groups, rows=rows)
    d["note_average"] = "The chart also draws the average across industries as a dashed line; WEF does not print those values, so they are not shown here."
    return d


FIGURES.append(fig_3_9)


# ---------------------------------------------------------------- legends, waffles, stacked bars


def legend_items(pno, box, label_size=7.0, swatch_max=12):
    """Legend entries: swatch colour + label text to its right (single line)."""
    pg = page(pno)
    sw = [r for r in pg.rects(box) if r["width"] <= swatch_max and r["height"] <= swatch_max]
    words = [w for w in pg.words(box) if abs(w["size"] - label_size) < 0.3]
    out = []
    sw.sort(key=lambda r: (round(cy(r)), r["x0"]))
    for i, s in enumerate(sw):
        nxt = [o["x0"] for o in sw if abs(cy(o) - cy(s)) < 2 and o["x0"] > s["x1"]]
        x_end = min(nxt) if nxt else 1e9
        ws = [w for w in words if abs(cy(w) - cy(s)) < 4 and s["x1"] <= w["x0"] < x_end]
        out.append({"label": text_of(sorted(ws, key=lambda w: w["x0"])), "colour": colour(s.get("non_stroking_color"))})
    return out


def waffle_legend(pno, box):
    """Waffle legends: a 7pt label line(s) directly above a 9pt printed value."""
    pg = page(pno)
    ws = pg.words(box)
    vals = [w for w in ws if abs(w["size"] - 9.0) < 0.3 and is_num(w["text"])]
    out = []
    for v in sorted(vals, key=lambda w: (round(w["top"]), w["x0"])):
        lab = [w for w in ws if abs(w["size"] - 7.0) < 0.3 and 0 < v["top"] - w["top"] < 14 and abs(w["x0"] - v["x0"]) < 70 and w["x0"] >= v["x0"] - 1]
        # keep only the label column that starts at the value's x
        line = [w for w in lab if w["x0"] >= v["x0"] - 1 and w["x0"] < v["x0"] + 75]
        out.append({"label": text_of(sorted(line, key=lambda w: w["x0"])), "values": {"share": pval(v["text"])}})
    return out


def fig_3_15():
    rows = waffle_legend(58, Box(380, 380, 580, 600))
    assert [r["label"] for r in rows] == ["Do not require training", "Will be upskilled in post", "Will be reskilled and redeployed", "Unlikely to be upskilled"], rows
    return header(58, "FIGURE 3.15", chapter=3, section="3.5", chart={"kind": "waffle", "unit": "%", "total": 100},
                  series=[{"key": "share", "label": "Share of workers"}], rows=rows)


def fig_3_17():
    rows = waffle_legend(61, Box(380, 100, 580, 300))
    assert len(rows) == 6, rows
    return header(61, "FIGURE 3.17", chapter=3, section="3.5", chart={"kind": "waffle", "unit": "%", "total": 100},
                  series=[{"key": "share", "label": "Share of employers"}], rows=rows)


TRAINING_SERIES = [
    ("none", "Do not require training", (0.176, 0.337, 0.639)),
    ("upskilled", "Will be upskilled in post", (0.322, 0.569, 1.0)),
    ("reskilled", "Will be reskilled and redeployed", (0.592, 0.741, 1.0)),
    ("unlikely", "Unlikely to be upskilled", (0.863, 0.914, 1.0)),
]


def fig_3_16():
    leg = legend_items(59, Box(140, 465, 580, 480))
    assert [l["label"] for l in leg] == [s[1] for s in TRAINING_SERIES], leg
    ser = {k: c for k, _, c in TRAINING_SERIES}
    rows, _ = hbars(59, Box(140, 98, 562, 423), Box(0, 98, 139, 423), ser, value_box=Box(140, 98, 562, 423))
    out = []
    for r in rows:
        for k in ser:
            assert r["values"].get(k, {}).get("src") == "printed", (r["label"], k)
        out.append({"label": r["label"], "entity": match_industry(r["label"]), "values": r["values"]})
    assert all(r["entity"] for r in out), [r["label"] for r in out if not r["entity"]]
    return header(59, "FIGURE 3.16", chapter=3, section="3.5", chart={"kind": "stacked-bar", "unit": "%", "max": 100},
                  series=[{"key": k, "label": l} for k, l, _ in TRAINING_SERIES], rows=out)


FIGURES += [fig_3_15, fig_3_16, fig_3_17]


# ---------------------------------------------------------------- Box 3.3 (Coursera)


def box_3_3():
    pno = 42
    pg = page(pno)
    plot = Box(140, 390, 562, 625)
    ser = {"curriculum": (0.592, 0.741, 1.0), "learners": (0.275, 0.49, 0.878)}
    leg = legend_items(pno, Box(130, 710, 580, 725))
    assert [l["label"] for l in leg] == ["Curriculum", "Learners"], leg
    ax = make_axis(pg, plot, Box(110, 390, 139, 630), "y")
    bars = [r for r in pg.rects(plot) if r["width"] > 3 and any(near(colour(r.get("non_stroking_color")), c) for c in ser.values())]
    nums = [w for w in pg.tokens(Box(140, 380, 562, 625)) if is_num(w["text"])]
    sq = [r for r in pg.rects(Box(140, 636, 562, 690)) if 4 < r["width"] < 10]
    row_ys = cluster([cy(s) for s in sq], 2)
    col_xs = cluster([cx(s) for s in sq], 3)
    assert len(row_ys) == 5 and len(col_xs) == 15, (row_ys, col_xs)
    rows = []
    for x in col_xs:
        cats = []
        for cat, ry in zip(CAT_ORDER, row_ys):
            s = [q for q in sq if abs(cx(q) - x) < 4 and abs(cy(q) - ry) < 2][0]
            if not near(colour(s.get("non_stroking_color")), (0.804, 0.804, 0.804), 0.03):
                assert near(colour(s.get("non_stroking_color")), SKILL_COLOURS[cat], 0.03)
                cats.append(SKILL_CATEGORIES[cat])
        vals = {}
        for b in [b for b in bars if abs(cx(b) - x) < 12]:
            k = next(k for k, c in ser.items() if near(colour(b.get("non_stroking_color")), c))
            cand = [w for w in nums if abs(cx(w) - cx(b)) < 5 and -2 < b["top"] - w["bottom"] < 8]
            if cand:
                vals[k] = pval(cand[0]["text"])
            else:
                vals[k] = val(ax.length(b["bottom"] - b["top"]), "measured")
        label = " + ".join(cats) if len(cats) > 1 else f"{cats[0]} (within category)"
        rows.append({"label": label, "categories": cats, "values": vals})
    return header(pno, "FIGURE B3.2", chapter=3, section="3.2", box="BOX 3.3", partner="Coursera",
                  chart={"kind": "combo-columns", "unit": "%", "max": 25, "matrix": [SKILL_CATEGORIES[c] for c in CAT_ORDER]},
                  series=[{"key": "curriculum", "label": "Curriculum"}, {"key": "learners", "label": "Learners"}], rows=rows)


FIGURES.append(box_3_3)


# ---------------------------------------------------------------- Box 3.4 (Workhuman)


def box_3_4():
    """Figure B3.3: panel headings (skill, number of pairs, median award) are printed; the scatter points
    inside each panel are not individually labelled with values, so only the printed headings are used."""
    import re

    rows = []
    for pno in (55, 56):
        text = page(pno).p.extract_text(x_tolerance=1.5)
        for line in text.split("\n"):
            for name, n, award in re.findall(r"\s*(.+?), (\d+) pairs, median award \$([\d.]+)", line):
                rows.append({"label": name.strip(), "entity": match_skill(name), "page": pno,
                             "values": {"pairs": pval(n), "median_award": {**pval(award), "t": "$" + award}}})
    assert len(rows) == 12, rows
    d = header(55, "FIGURE B3.3", chapter=3, section="3.4", box="BOX 3.4", partner="Workhuman", pages=[55, 56],
               chart={"kind": "bar", "unit": "USD", "value": "median_award"},
               series=[{"key": "median_award", "label": "Median award value (USD)"}, {"key": "pairs", "label": "Skill pairs in the top 50", "column": True}],
               rows=rows)
    d["note_points"] = "Each panel in the report also plots individual skill pairs by message volume and average award value. Those points are not printed as numbers, so they are not reproduced here."
    return d


FIGURES.append(box_3_4)


# ---------------------------------------------------------------- Box 3.5 (Indeed)


def box_3_5_indeed():
    from charts import line_legend, polyline

    pno = 60
    pg = page(pno)
    plot = Box(140, 215, 562, 452)
    # Year labels sit on their gridlines except the first, which is edge-aligned at the plot's left edge.
    vg = gridlines(pg, plot, "v")
    years = {w["text"]: cx(w) for w in pg.words(Box(140, 456, 562, 468))}
    xpairs = []
    for y, x in years.items():
        g = min(vg, key=lambda q: abs(q - x))
        if abs(g - x) < 2:
            xpairs.append((g, int(y)))
    xaxis = Axis(xpairs)
    assert len(xpairs) >= 7 and xaxis.resid < 0.2, (xpairs, xaxis.resid)
    yaxis = make_axis(pg, plot, Box(110, 210, 139, 456), "y")
    leg = line_legend(pno, Box(130, 495, 400, 510))
    assert [l["label"] for l in leg] == ["Low", "Medium", "High"], leg
    ends = sorted([w for w in pg.words(Box(562, 215, 595, 452)) if is_num(w["text"])], key=cy)
    series, rows = [], []
    for l in leg:
        pts = polyline(pno, plot, l["colour"], xaxis, yaxis)
        end = min(ends, key=lambda w: abs(parse_num(w["text"]) - pts[-1][1]))
        assert abs(parse_num(end["text"]) - pts[-1][1]) < 0.3, (l, end["text"], pts[-1])
        key = slug(l["label"])
        series.append({"key": key, "label": l["label"] + " AI exposure"})
        rows.append({"label": l["label"], "key": key, "points": pts, "end": {**pval(end["text"]), "measured": pts[-1][1]}})
    d = header(pno, "FIGURE B3.4", chapter=3, section="3.5", box="BOX 3.5", partner="Indeed",
               chart={"kind": "line", "unit": "%", "x": "year", "min": 0, "max": 12, "points_src": "measured"},
               series=series, rows=rows)
    d["note_points"] = "Line positions are measured from the chart. The end-of-line labels are printed in the report."
    return d


FIGURES.append(box_3_5_indeed)


# ---------------------------------------------------------------- 3.13


def fig_3_13():
    """Bubble chart. Every bubble sits at the values printed for the same skill in Figure 3.3 (x) and the
    net increase column of Figure 3.6 (y); this is checked against the measured centres (all within 0.6pp).
    Bubble size (hard to hire among respondents who rate the skill as core) is not printed and its legend
    is not a reliable scale, so it is not reproduced."""
    pno = 53
    pg = page(pno)
    plot = Box(140, 425, 565, 680)
    cc = circle_centres(pg, plot, 1, 40)
    xa = make_axis(pg, plot, Box(130, 673, 570, 685), "x")
    ya = make_axis(pg, plot, Box(110, 430, 139, 675), "y")
    f33 = {r["entity"]: r for r in fig_3_3()["rows"]}
    f36 = {r["entity"]: r for r in fig_3_6()["rows"]}
    rows = []
    for e, r in f33.items():
        px, py = r["values"]["share"]["v"], f36[e]["values"]["net"]["v"]
        b = min(cc, key=lambda b: (xa(b["x"]) - px) ** 2 + (ya(b["y"]) - py) ** 2)
        mx, my = round(xa(b["x"]), 1), round(ya(b["y"]), 1)
        assert abs(mx - px) < 0.6 and abs(my - py) < 0.6, (e, px, py, mx, my)
        rows.append({"label": r["label"], "entity": e, "group": r["group"], "values": {
            "core": {**r["values"]["share"], "measured": mx, "where": "Figure 3.3"},
            "net": {**f36[e]["values"]["net"], "measured": my, "where": "Figure 3.6"},
        }})
    d = header(pno, "FIGURE 3.13", chapter=3, section="3.5",
               chart={"kind": "scatter", "x": "core", "y": "net", "unit": "%", "xmin": 0, "xmax": 60, "ymin": -20, "ymax": 80},
               series=[{"key": "core", "label": "Share of employers rating the skill as a core skill today"},
                       {"key": "net", "label": "Net change in use by 2032 (increasing - decreasing, percentage points)"}],
               groups=[SKILL_CATEGORIES[c] for c in CAT_ORDER], rows=rows)
    d["note_points"] = ("Each point's position matches the values printed for that skill in Figures 3.3 and 3.6, which are used here. "
                        "The report also sizes each bubble by the share of employers who find the skill hard to hire; those values are not printed, so bubble size is not shown.")
    return d


FIGURES.append(fig_3_13)


# ---------------------------------------------------------------- 3.18


def labelled_scatter(pno, plot, x_tick_box, y_tick_box, exclude=(), max_d=12, entity=None, partial=False, skip_boxes=(), min_d=1, max_cost=16, point_fill=None,
                     xdrop=False, ydrop=False):
    """Scatter of labelled points; both coordinates measured. Returns rows plus axes.
    partial=True: only some points carry labels; unlabelled points are left out."""
    from pdfgeom import label_points, text_lines

    pg = page(pno)
    pts = circle_centres(pg, plot, min_d, max_d)
    if point_fill is not None:
        pts = [p for p in pts if p["fill"] and near(p["fill"], point_fill)]
    labs = [l for l in text_lines([w for w in pg.words(plot) if not is_num(w["text"])]) if not any(e in l["text"] for e in exclude)]
    labs = [l for l in labs if not any(b.x0 <= l["x0"] <= b.x1 and b.top <= l["y"] <= b.bottom for b in skip_boxes)]
    leaders = [l for l in pg.lines(plot) if (l["x1"] - l["x0"]) < 25 and (l["bottom"] - l["top"]) < 25 and (l["x1"] - l["x0"]) + (l["bottom"] - l["top"]) > 2]
    if partial:
        assert len(labs) <= len(pts), (pno, len(labs), len(pts))
    else:
        assert len(labs) == len(pts), (pno, len(labs), len(pts), [l["text"] for l in labs])
    xa = make_axis(pg, plot, x_tick_box, "x", drop_edges=xdrop)
    ya = make_axis(pg, plot, y_tick_box, "y", drop_edges=ydrop)
    rows = []
    for lab, p, c in label_points(pts, labs, leaders, max_cost=max_cost):
        row = {"label": lab["text"], "_p": p, "values": {"x": val(xa(p["x"]), "measured"), "y": val(ya(p["y"]), "measured")}}
        if entity:
            row["entity"] = entity(lab["text"])
        rows.append(row)
    return rows, xa, ya


def fig_3_18():
    pno = 62
    pg = page(pno)
    plot = Box(140, 85, 565, 330)
    rows, xa, ya = labelled_scatter(pno, plot, Box(130, 330, 570, 340), Box(110, 88, 139, 330), exclude=("ROI",), entity=match_industry)
    corner = {l["text"]: l for l in __import__("pdfgeom").text_lines(pg.words(plot)) if "ROI" in l["text"]}
    vg = [g for g in gridlines(pg, plot, "v") if 150 < g < 550]
    hg = [g for g in gridlines(pg, plot, "h") if 100 < g < 320]
    mx = [g for g in vg if abs(xa(g) - round(xa(g))) > 0.05]
    my = [g for g in hg if abs(ya(g) - round(ya(g))) > 0.05]
    assert len(mx) == 1 and len(my) == 1, (vg, hg)
    colours = {}
    for r in rows:
        p = r.pop("_p")
        q = ("Faster" if p["x"] < mx[0] else "Slower") + " ROI, " + ("higher" if p["y"] < my[0] else "lower") + " training"
        assert q in corner, q
        r["group"] = q
        colours.setdefault(q, set()).add(p["fill"])
        assert r["entity"], r["label"]
    assert all(len(c) == 1 for c in colours.values()), colours
    d = header(pno, "FIGURE 3.18", chapter=3, section="3.5",
               chart={"kind": "scatter", "x": "x", "y": "y", "unit": "%", "xmin": 10, "xmax": 30, "ymin": 55, "ymax": 75,
                      "median_lines": {"x": round(xa(mx[0]), 1), "y": round(ya(my[0]), 1), "src": "measured"}},
               series=[{"key": "x", "label": "Share of employers expecting ROI in more than 1 year"},
                       {"key": "y", "label": "Share of the workforce being trained"}],
               groups=["Faster ROI, higher training", "Slower ROI, higher training", "Faster ROI, lower training", "Slower ROI, lower training"], rows=rows)
    d["note_points"] = "Point positions are measured from the chart; the report does not print these values. Quadrants are as drawn in the report."
    return d


FIGURES.append(fig_3_18)


# ---------------------------------------------------------------- 3.2


def _interp(pts, x):
    pts = sorted(pts)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 - 0.01 <= x <= x1 + 0.01:
            return y0 + (y1 - y0) * ((x - x0) / (x1 - x0) if x1 != x0 else 0)
    raise ValueError(x)


def _band_at(poly, x):
    """Upper and lower edges of a closed band polygon at page x."""
    ys = []
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if min(x0, x1) - 0.01 <= x <= max(x0, x1) + 0.01 and x1 != x0:
            ys.append(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
    return min(ys), max(ys)


def fig_3_2():
    pno = 36
    pg = page(pno)
    ya = make_axis(pg, Box(140, 285, 565, 405), Box(110, 280, 139, 408), "y")
    blue = (0.259, 0.431, 0.831)
    panels = []
    for name, box, xs in [
        ("Expected workforce size change", Box(140, 290, 350, 410), None),
        ("Expected workforce adaptability", Box(355, 290, 565, 410), [0, 20, 40, 60, 80, 100]),
    ]:
        line = [c for c in pg.curves(box) if not c.get("fill") and near(colour(c.get("stroking_color")), blue)][0]
        band = [c for c in pg.curves(box) if c.get("fill") and near(colour(c.get("non_stroking_color")), blue)][0]
        poly = [tuple(p) for p in band["pts"]]
        pts = []
        if xs is None:
            cats = [text_of(sorted([w for w in pg.words(Box(box.x0, 410, box.x1, 428)) if abs(cx(w) - x) < 25 or (i == 0 and w["x0"] < box.x0 + 30) or (i == 4 and w["x1"] > box.x1 - 30)], key=lambda w: (round(w["top"]), w["x0"])))
                    for i, x in enumerate([p[0] for p in line["pts"]])]
            for (x, y), cat in zip(line["pts"], cats):
                lo, hi = _band_at(poly, x)
                pts.append({"x": cat, "y": val(ya(y), "measured"), "ci_low": val(ya(hi), "measured"), "ci_high": val(ya(lo), "measured")})
        else:
            xa = make_axis(pg, box, Box(box.x0 - 5, 410, box.x1 + 8, 420), "x")
            for xv in xs:
                px = xa.inv(xv)
                y = _interp([tuple(p) for p in line["pts"]], px)
                lo, hi = _band_at(poly, px)
                pts.append({"x": xv, "y": val(ya(y), "measured"), "ci_low": val(ya(hi), "measured"), "ci_high": val(ya(lo), "measured")})
        panels.append({"label": name, "points": pts})
    d = header(pno, "FIGURE 3.2", chapter=3, section="3.1",
               chart={"kind": "trend-panels", "unit": "%", "min": 0, "max": 60, "points_src": "measured"},
               series=[{"key": "y", "label": "Average share of core skills expected to change"}], rows=panels)
    d["note_points"] = "Line and band positions are measured from the chart at each category (left) and every 20 points (right). The report does not print these values."
    return d


FIGURES.append(fig_3_2)


# ---------------------------------------------------------------- Box 3.2 (Coursera)


# Values stated in the Box 3.2 text (p.38) for specific quarters.
TEXT_B3_1 = {
    "AI literacy": {("consumer", "2025 Q4"): 2.6, ("enterprise", "2025 Q4"): 5.0},
    "AI, automation and data application": {("consumer", "2023 Q1"): 11.4, ("consumer", "2025 Q4"): 14.3,
                                            ("enterprise", "2023 Q1"): 8.7, ("enterprise", "2025 Q4"): 12.4},
}


def box_3_2():
    from pdfgeom import text_lines

    pno = 39
    pg = page(pno)
    leg = legend_items(pno, Box(130, 730, 400, 745))
    assert [l["label"] for l in leg] == ["Consumer", "Enterprise"], leg
    strokes = {slug(l["label"]): l["colour"] for l in leg}
    lines = [c for c in pg.curves(Box(130, 80, 570, 700)) if not c.get("fill") and c.get("stroke")]
    panels = {}
    for c in lines:
        panels.setdefault((round(c["x0"]), round(max(p[1] for p in c["pts"]) // 40)), []).append(c)
    # panel frames from the filled areas (they reach the zero line)
    areas = [c for c in pg.curves(Box(130, 80, 570, 700)) if c.get("fill")]
    frames = sorted({(round(a["x0"], 1), round(a["x1"], 1), round(a["bottom"], 1)) for a in areas}, key=lambda f: (f[2], f[0]))
    rows = []
    for x0, x1, bottom in frames:
        tick_box = Box(x0 - 32, bottom - 125, x0 - 1, bottom + 5)
        ticks = [w for w in pg.words(tick_box) if is_num(w["text"])]
        top_tick = min(cy(w) for w in ticks)
        plot = Box(x0 - 1, top_tick - 3, x1 + 1, bottom + 1)
        ya = make_axis(pg, plot, tick_box, "y")
        title_ws = [w for w in pg.words(Box(x0 - 3, top_tick - 14, x1 + 5, top_tick - 2)) if not is_num(w["text"])]
        title = text_of(sorted(title_ws, key=lambda w: w["x0"]))
        # quarters: 24 evenly spaced positions from 2020 Q1 (left edge) to 2025 Q4 (right edge)
        step = (x1 - x0) / 23
        series = {}
        for key, col in strokes.items():
            cs = [c for c in lines if near(colour(c.get("stroking_color")), col) and x0 - 1 <= c["x0"] and c["x1"] <= x1 + 1 and plot.top - 2 <= c["top"] and c["bottom"] <= bottom + 1]
            assert len(cs) == 1, (title, key, len(cs))
            pts = []
            for x, y in cs[0]["pts"]:
                q = (x - x0) / step
                assert abs(q - round(q)) < 0.08, (title, key, x, q)
                q = int(round(q))
                pts.append([f"{2020 + q // 4} Q{q % 4 + 1}", round(ya(y), 2)])
            series[key] = pts
        row = {"label": title, "entity": match_skill(title), "series": series}
        tv = TEXT_B3_1.get(title)
        if tv:
            row["printed_points"] = {}
            for (key, q), v in tv.items():
                m = dict(series[key]).get(q)
                assert m is not None and abs(m - v) < 0.15, (title, key, q, m, v)
                row["printed_points"].setdefault(key, {})[q] = {"v": v, "src": "printed", "t": f"{v}%", "measured": m, "where": "text p.38"}
        rows.append(row)
    assert len(rows) == 7, [r["label"] for r in rows]
    d = header(pno, "FIGURE B3.1", chapter=3, section="3.2", box="BOX 3.2", partner="Coursera",
               chart={"kind": "line-panels", "unit": "%", "x": "quarter", "points_src": "measured"},
               series=[{"key": "consumer", "label": "Consumer"}, {"key": "enterprise", "label": "Enterprise"}], rows=rows)
    d["note_points"] = ("Quarterly values are measured from the chart lines; Coursera's figures are not printed in the chart. "
                        "Where a line has no corner at a quarter, that quarter is not listed.")
    return d


FIGURES.append(box_3_2)


if __name__ == "__main__":
    import json
    import sys

    names = sys.argv[1:]
    for f in FIGURES:
        if names and f.__name__ not in names:
            continue
        d = f()
        print(f.__name__, d["title"], "|", d["subtitle"][:60], "| rows", len(d["rows"]))
        for r in d["rows"][:3] + d["rows"][-2:]:
            print("   ", json.dumps(r)[:220])
