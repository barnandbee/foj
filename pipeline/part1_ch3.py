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
