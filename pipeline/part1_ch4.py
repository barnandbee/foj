"""Part I, Chapter 4: Job transitions."""
from __future__ import annotations

import re

from charts import Axis, Box, cluster, hbars, is_num, line_legend, make_axis, pval, strip
from entities import SKILL_CATEGORIES, SKILL_COLOURS, match_industry, match_skill
from part1_ch12 import column, header
from part1_ch3 import CAT_ORDER, legend_items, labelled_scatter
from pdfgeom import circle_centres, colour, cx, cy, gridlines, labels_for_rows, near, page, parse_num, slug, text_lines, text_of, val

GREY = (0.804, 0.804, 0.804)


def combo_matrix(pno, matrix_box, cat_rows):
    """Category matrix under a column chart: per column x, the categories whose square is coloured."""
    pg = page(pno)
    sq = [r for r in pg.rects(matrix_box) if 4 < r["width"] < 10]
    row_ys = cluster([cy(s) for s in sq], 2)
    col_xs = cluster([cx(s) for s in sq], 3)
    assert len(row_ys) == len(cat_rows), (pno, row_ys)
    cols = []
    for x in col_xs:
        cats = []
        for cat, ry in zip(cat_rows, row_ys):
            s = [q for q in sq if abs(cx(q) - x) < 4 and abs(cy(q) - ry) < 2][0]
            c = colour(s.get("non_stroking_color"))
            if not near(c, GREY, 0.03):
                assert near(c, SKILL_COLOURS[cat], 0.03), (pno, cat, c)
                cats.append(SKILL_CATEGORIES[cat])
        cols.append((x, cats))
    return cols


def fig_4_1():
    pno = 65
    pg = page(pno)
    leg = legend_items(pno, Box(140, 410, 565, 426))
    assert [l["label"] for l in leg] == ["Declining", "Growing"], leg
    ser = {"declining": leg[0]["colour"], "growing": leg[1]["colour"]}
    cols = combo_matrix(pno, Box(140, 332, 565, 392), ["tech", "business", "human", "maker", "energy"])
    bars = [r for r in pg.rects(Box(140, 70, 565, 315)) if r["width"] > 3 and any(near(colour(r.get("non_stroking_color")), c) for c in ser.values())]
    nums = [w for w in pg.tokens(Box(140, 60, 565, 312)) if is_num(w["text"])]
    # slot offset of each series from the column centre, from the drawn bars
    off = {}
    for b in bars:
        k = next(k for k, c in ser.items() if near(colour(b.get("non_stroking_color")), c))
        x = min(cols, key=lambda c: abs(c[0] - cx(b)))[0]
        off.setdefault(k, []).append(cx(b) - x)
    off = {k: sum(v) / len(v) for k, v in off.items()}
    rows = []
    for x, cats in cols:
        vals = {}
        for k, o in off.items():
            cand = [w for w in nums if abs(cx(w) - (x + o)) < 3]
            assert len(cand) == 1, (x, k, [w["text"] for w in cand])
            vals[k] = pval(cand[0]["text"])
        rows.append({"label": " + ".join(cats), "categories": cats, "values": vals})
    return header(pno, "FIGURE 4.1", chapter=4, section="4.1",
                  chart={"kind": "combo-columns", "unit": "%", "max": 80, "matrix": [SKILL_CATEGORIES[c] for c in ["tech", "business", "human", "maker", "energy"]]},
                  series=[{"key": "declining", "label": "Declining"}, {"key": "growing", "label": "Growing"}], rows=rows)


FIGURES = [fig_4_1]


# ---------------------------------------------------------------- tables

from pdfgeom import rect_table  # noqa: E402


def table_fig(pno, label, box, section, chapter=4):
    head, rows = rect_table(pno, box)
    return header(pno, label, chapter=chapter, section=section, chart={"kind": "table"}, columns=head,
                  rows=[{"label": r[0], "cells": r} for r in rows])


def tab_4_1():
    return table_fig(69, "TABLE 4.1", Box(100, 340, 570, 560), "4.3")


def tab_4_2():
    return table_fig(71, "TABLE 4.2", Box(100, 515, 570, 700), "4.3")


def tab_4_3():
    return table_fig(75, "TABLE 4.3", Box(100, 260, 570, 440), "4.4")


# ---------------------------------------------------------------- stacked panels


def stacked_panels(pno, panels, legend_box, value_box_x=(140, 562), entity=None):
    """Horizontal 100% stacked bars in several titled panels, values printed in segments."""
    pg = page(pno)
    leg = legend_items(pno, legend_box)
    ser = {slug(l["label"]): l["colour"] for l in leg}
    rows = []
    for title, y0, y1 in panels:
        rs, _ = hbars(pno, Box(value_box_x[0], y0, value_box_x[1], y1), Box(0, y0, value_box_x[0] - 1, y1), ser,
                      value_box=Box(value_box_x[0], y0, value_box_x[1], y1))
        for r in rs:
            for k, v in r["values"].items():
                assert v["src"] == "printed", (pno, title, r["label"], k, v)
            row = {"label": r["label"], "panel": title, "values": r["values"]}
            rows.append(row)
    return [{"key": slug(l["label"]), "label": l["label"]} for l in leg], rows


def fig_4_6():
    series, rows = stacked_panels(71, [("Declining occupations", 98, 136), ("Growing occupations", 183, 221)], Box(130, 250, 570, 262))
    return header(71, "FIGURE 4.6", chapter=4, section="4.3", chart={"kind": "stacked-bar", "unit": "%", "max": 100, "panels": True}, series=series, rows=rows)


def fig_4_8():
    series, rows = stacked_panels(76, [("From declining into growing roles", 96, 134), ("From declining into declining roles", 170, 208), ("From growing into growing roles", 245, 283)],
                                  Box(130, 327, 570, 339))
    return header(76, "FIGURE 4.8", chapter=4, section="4.4", chart={"kind": "stacked-bar", "unit": "%", "max": 100, "panels": True}, series=series, rows=rows)


FIGURES += [tab_4_1, tab_4_2, tab_4_3, fig_4_6, fig_4_8]


# ---------------------------------------------------------------- Box 4.1 (LinkedIn)


def box_4_1():
    pno = 74
    pg = page(pno)
    plot = Box(140, 75, 565, 342)
    xa = make_axis(pg, plot, Box(130, 345, 570, 357), "x")
    # legend: circle + label
    leg = []
    for c in sorted(pg.curves(Box(140, 383, 560, 398)), key=lambda c: c["x0"]):
        col = colour(c.get("non_stroking_color"))
        if any(l["colour"] == col for l in leg):
            continue
        leg.append({"colour": col, "x": c["x1"]})
    words = pg.words(Box(140, 383, 560, 398))
    for i, l in enumerate(leg):
        x_end = leg[i + 1]["x"] - 8 if i + 1 < len(leg) else 600
        l["label"] = text_of(sorted([w for w in words if l["x"] <= w["x0"] < x_end], key=lambda w: w["x0"]))
    assert [l["label"] for l in leg] == ["Brazil", "India", "Mean", "United Kingdom", "United States"], leg
    dots = circle_centres(pg, plot, 1, 10)
    labels = labels_for_rows(pg.words(Box(0, 75, 139, 342)), sorted({round(d["y"], 0) for d in dots}))
    mean_nums = [w for w in pg.words(plot) if is_num(w["text"])]
    rows = []
    for y, lab in sorted(labels.items()):
        vals = {}
        for l in leg:
            ds = [d for d in dots if abs(d["y"] - y) < 2.5 and near(d["fill"], l["colour"])]
            if not ds:
                continue
            key = slug(l["label"])
            m = round(xa(ds[0]["x"]), 1)
            if key == "mean":
                w = [w for w in mean_nums if abs(cy(w) - (y - 7)) < 4]
                assert len(w) == 1 and abs(parse_num(w[0]["text"]) - m) < 0.6, (lab, m, [x["text"] for x in w])
                vals[key] = {**pval(w[0]["text"]), "measured": m}
            else:
                vals[key] = val(m, "measured")
        rows.append({"label": lab, "values": vals})
    # largest origin industries (printed table below the chart)
    lines = text_lines(pg.words(Box(30, 440, 580, 670)), gap=6)
    for r in rows:
        mine = [l for l in lines if l["x0"] > 160 and any(abs(l["y"] - q["y"]) < 4 for q in lines if q["x0"] < 160 and q["text"] in r["label"])]
        origins = []
        for l in sorted(mine, key=lambda l: l["x0"]):
            m = re.match(r"(.+) (\d+(?:\.\d+)?%)$", l["text"])
            origins.append({"industry": m.group(1), "share": pval(m.group(2))})
        assert len(origins) == 2, (r["label"], origins)
        r["origins"] = origins
    assert len(rows) == 14, [r["label"] for r in rows]
    d = header(pno, "FIGURE B4.1", chapter=4, section="4.3", box="BOX 4.1", partner="LinkedIn",
               chart={"kind": "dot-range", "unit": "%", "min": 10, "max": 45, "highlight": "mean"},
               series=[{"key": slug(l["label"]), "label": l["label"]} for l in leg], rows=rows)
    d["note_points"] = "Country dots are measured from the chart; the mean is printed. The two largest origin industries are printed in the table below the chart."
    return d


FIGURES.append(box_4_1)


# ---------------------------------------------------------------- 4.10

from part1_ch12 import diverging_axis  # noqa: E402

LIGHT = {
    "business": (0.729, 0.827, 1.0), "energy": (0.6, 0.929, 0.796), "human": (0.659, 0.718, 0.839),
    "maker": (1.0, 0.835, 0.6), "tech": (0.867, 0.682, 0.953),
}

TEXT_4_10 = {
    "From declining into growing roles": {
        ("Analytical and systems thinking", "narrows"): (32, "text p.76"),
        ("Curiosity and lifelong learning", "narrows"): (31, "text p.76"),
        ("Creative thinking", "narrows"): (29, "text p.76"),
        ("Design and user experience", "widens"): (16, "text p.76"),
        ("Design and user experience", "narrows"): (0, "text p.76"),
        ("Mathematical and statistical thinking", "widens"): (16, "text p.76"),
        ("Mathematical and statistical thinking", "narrows"): (0, "text p.76"),
        ("Motivation and self-awareness", "widens"): (0, "text p.76"),
        ("Motivation and self-awareness", "narrows"): (0, "text p.76"),
        ("Programming", "widens"): (0, "text p.76"),
        ("Programming", "narrows"): (0, "text p.76"),
    },
    "From growing into growing roles": {
        ("Customer service and service orientation", "net"): (41, "text p.77"),
        ("Curiosity and lifelong learning", "net"): (28, "text p.77"),
        ("Analytical and systems thinking", "net"): (22, "text p.77"),
        ("Marketing and media", "net"): (19, "text p.77"),
        ("Design and user experience", "widens"): (122, "text p.77"),
        ("Design and user experience", "narrows"): (17, "text p.77"),
        ("Design and user experience", "net"): (-105, "text p.77"),
        ("Talent management", "net"): (-86, "text p.77"),
    },
}


def fig_4_10():
    pno = 78
    pg = page(pno)
    labels = text_lines([w for w in pg.words(Box(0, 95, 139, 396))], gap=4)
    leg = legend_items(pno, Box(130, 478, 570, 506))
    cats = {l["label"]: l["colour"] for l in leg}
    assert len(cats) == 5, leg
    dark = list(SKILL_COLOURS.values())
    light = list(LIGHT.values())
    panels = [("From declining into growing roles", Box(142, 95, 346, 396), Box(130, 400, 350, 412)),
              ("From growing into growing roles", Box(356, 95, 562, 396), Box(352, 400, 570, 412))]
    rows = {l["text"]: {"label": l["text"], "entity": match_skill(l["text"]), "y": l["y"], "panels": {}} for l in labels}
    for title, plot, tick_box in panels:
        ax = diverging_axis(pg, plot, tick_box)
        zero = ax.inv(0)
        segs = [r for r in pg.rects(plot) if r["height"] > 3 and r["width"] > 0.2]
        tv = TEXT_4_10.get(title, {})
        for lab, row in rows.items():
            vals = {}
            for s in [s for s in segs if abs(cy(s) - row["y"]) < 3]:
                c = colour(s.get("non_stroking_color"))
                if any(near(c, d) for d in dark):
                    k = "narrows"
                    assert s["x0"] >= zero - 0.5
                elif any(near(c, d) for d in light):
                    k = "widens"
                    assert s["x1"] <= zero + 0.5
                else:
                    continue
                vals[k] = round(ax.length(s["x1"] - s["x0"]), 1)
            out = {}
            for k in ("widens", "narrows"):
                m = vals.get(k, 0.0)
                t = tv.get((lab, k))
                out[k] = val(t[0], "printed", measured=m, where=t[1]) if t else val(m, "measured")
                if t:
                    assert abs(t[0] - m) < 1.5, (title, lab, k, t, m)
            t = tv.get((lab, "net"))
            if t:
                m = round(vals.get("narrows", 0) - vals.get("widens", 0), 1)
                assert abs(t[0] - m) < 2, (title, lab, t, m)
                out["net"] = val(t[0], "printed", measured=m, where=t[1])
            row["panels"][title] = out
    out = []
    for r in rows.values():
        r.pop("y")
        out.append(r)
    d = header(pno, "FIGURE 4.10", chapter=4, section="4.4",
               chart={"kind": "diverging-panels", "unit": "pathways", "panels": [p[0] for p in panels]},
               series=[{"key": "widens", "label": "Widens the gap", "side": "left"}, {"key": "narrows", "label": "Narrows the gap", "side": "right"}],
               rows=out)
    d["note_points"] = "Bar lengths are measured from the chart; values stated in the report text are used where given."
    return d


FIGURES.append(fig_4_10)


# ---------------------------------------------------------------- 4.9


def dots_by_colour(pg, box, colours, d=(5, 9)):
    """Circles of given fill colours, keeping overlapping circles of different colours."""
    out = {k: [] for k in colours}
    for c in pg.curves(box):
        w = c["x1"] - c["x0"]
        if not (d[0] <= w <= d[1] and abs(w - (c["bottom"] - c["top"])) < 0.6 and c.get("fill")):
            continue
        col = colour(c.get("non_stroking_color"))
        for k, kc in colours.items():
            if near(col, kc) and not any(abs(cx(c) - p[0]) < 0.3 and abs(cy(c) - p[1]) < 0.3 for p in out[k]):
                out[k].append((cx(c), cy(c)))
    return out


def fig_4_9():
    pno = 77
    pg = page(pno)
    plot = Box(140, 80, 565, 372)
    xa = make_axis(pg, plot, Box(130, 373, 570, 385), "x")
    groups = ("Clear pathways", "Stretch pathways", "Limited pathways")
    lines = text_lines(pg.words(Box(0, 80, 139, 372)), gap=4)
    dots = dots_by_colour(pg, plot, {"y2027": (0.592, 0.741, 1.0), "y2032": (0.176, 0.337, 0.639)})
    rows, grp = [], None
    for l in sorted(lines, key=lambda l: l["y"]):
        if l["text"] in groups:
            grp = l["text"]
            continue
        vals = {}
        for k, pts in dots.items():
            p = [p for p in pts if abs(p[1] - l["y"]) < 3]
            assert len(p) == 1, (l["text"], k, p)
            vals[k] = val(xa(p[0][0]), "measured")
        rows.append({"label": l["text"], "group": grp, "values": vals})
    assert len(rows) == 24, len(rows)
    d = header(pno, "FIGURE 4.9", chapter=4, section="4.4",
               chart={"kind": "dumbbell", "unit": "pathways", "min": 0, "max": 12},
               series=[{"key": "y2027", "label": "2027"}, {"key": "y2032", "label": "2032"}], groups=list(groups), rows=rows)
    d["note_points"] = "Dot positions are measured from the chart; the counts are not printed."
    return d


FIGURES.append(fig_4_9)


# ---------------------------------------------------------------- 4.3 / 4.4 skill scatters


def _cat_of(fill):
    for k, c in SKILL_COLOURS.items():
        if near(fill, c, 0.03):
            return SKILL_CATEGORIES[k]
    return None


TEXT_4_3 = {
    "Analytical and systems thinking": {"x": (25, "text p.66"), "y": (76, "text p.66"), "gap": (51, "text p.66")},
    "Creative thinking": {"gap": (45, "text p.66")},
    "Curiosity and lifelong learning": {"gap": (38, "text p.66")},
    "Customer service and service orientation": {"gap": (-12, "text p.66")},
}


def _skill_scatter(pno, label, plot, xt, yt, exclude, skip, text, xlab, ylab, rng, section, note):
    rows, xa, ya = labelled_scatter(pno, plot, xt, yt, exclude=exclude, partial=True, skip_boxes=skip)
    total = len(circle_centres(page(pno), plot, 1, 12))
    for r in rows:
        p = r.pop("_p")
        r["entity"] = match_skill(r["label"])
        r["group"] = _cat_of(p["fill"])
        tv = text.get(r["label"], {})
        for k in ("x", "y"):
            if k in tv:
                m = r["values"][k]["v"]
                assert abs(m - tv[k][0]) < 1.6, (r["label"], k, m, tv[k])
                r["values"][k] = val(tv[k][0], "printed", measured=m, where=tv[k][1])
        if "gap" in tv:
            m = round(r["values"]["y"].get("measured", r["values"]["y"]["v"]) - r["values"]["x"].get("measured", r["values"]["x"]["v"]), 1)
            assert abs(m - tv["gap"][0]) < 1.6, (r["label"], m, tv["gap"])
            r["values"]["gap"] = val(tv["gap"][0], "printed", measured=m, where=tv["gap"][1])
    d = header(pno, label, chapter=4, section=section,
               chart={"kind": "scatter", "x": "x", "y": "y", "unit": "%", "xmin": rng[0], "xmax": rng[1], "ymin": rng[2], "ymax": rng[3], "diagonal": True},
               series=[{"key": "x", "label": xlab}, {"key": "y", "label": ylab}, {"key": "gap", "label": "Gap (growing minus declining)", "column": True}],
               groups=[SKILL_CATEGORIES[c] for c in CAT_ORDER], rows=rows)
    d["note_points"] = note.format(n=len(rows), total=total)
    return d


def fig_4_3():
    d = _skill_scatter(67, "FIGURE 4.3", Box(140, 70, 565, 320), Box(130, 318, 570, 330), Box(110, 75, 139, 318),
                          ("More often",), (Box(405, 180, 552, 262),), TEXT_4_3,
                          "Declining jobs (% of jobs)", "Growing jobs (% of jobs)", (0, 100, 0, 100), "4.1",
                          "The chart labels {n} skills; their positions are measured from the chart. The other plotted points are not labelled in the report and are left out, apart from the cross-cutting skills that the report lists in a box (no positions given).")
    d["extra"] = box_list(67, Box(405, 180, 552, 262))
    return d


FIGURES += [fig_4_3]


def box_list(pno, box):
    """A small text box inside a chart: a title line and bullet items (verbatim)."""
    lines = sorted(text_lines(page(pno).words(box), gap=6), key=lambda l: l["y"])
    title = lines[0]["text"]
    items = []
    for l in lines[1:]:
        t = l["text"].lstrip("•").strip()
        t = re.sub(r"\bAl\b", "AI", t)  # the PDF text layer encodes 'AI' as 'Al' in these boxes
        item = {"label": t}
        try:
            item["entity"] = match_skill(t)
        except KeyError:
            pass
        items.append(item)
    return {"title": title, "items": items}


def fig_4_4():
    d = _skill_scatter(68, "FIGURE 4.4", Box(140, 200, 565, 442), Box(130, 444, 570, 456), Box(110, 203, 139, 442),
                       (), (Box(462, 334, 556, 400),), {},
                       "Net share expecting expansion: declining jobs", "Net share expecting expansion: growing jobs", (-100, 100, -100, 100), "4.2",
                       "The chart labels {n} skills; their positions are measured from the chart. The skills expected to grow in both groups are listed in a box in the report without positions; other unlabelled points are left out.")
    d["series"] = d["series"][:2]
    d["extra"] = box_list(68, Box(462, 334, 556, 400))
    return d


FIGURES += [fig_4_4]


# ---------------------------------------------------------------- 4.5


def fig_4_5():
    """Labelled declining roles. Labels sit loosely around their points, so each label is matched to a point using
    both distance and agreement between the point's x position and the role's net growth in Figure 2.2 (the
    report states the x-axis is that same projected net growth). Both coordinates are reported as measured."""
    import math

    from entities import norm_job
    from part1_ch12 import fig_2_2
    from pdfgeom import assign

    pno = 70
    pg = page(pno)
    plot = Box(140, 70, 565, 325)
    from entities import footnote_aliases

    f22 = fig_2_2()
    aliases = footnote_aliases(f22["note"], [r["label"] for r in f22["rows"]])
    net22 = {}
    for r in f22["rows"]:
        net22[norm_job(r["label"].rstrip("*"))] = (r["label"], r["values"]["net"]["v"])
        if r["label"] in aliases:
            net22[norm_job(aliases[r["label"]])] = (r["label"], r["values"]["net"]["v"])
    # every filled circle is one role; identical positions are kept as separate roles
    pts = [{"x": cx(c), "y": cy(c), "fill": colour(c.get("non_stroking_color"))} for c in pg.curves(plot)
           if c.get("fill") and abs((c["x1"] - c["x0"]) - (c["bottom"] - c["top"])) < 0.6 and (c["x1"] - c["x0"]) < 12]
    xa = make_axis(pg, plot, Box(130, 330, 570, 340), "x")
    ya = make_axis(pg, plot, Box(110, 75, 139, 330), "y")
    labs = text_lines([w for w in pg.words(plot) if not is_num(w["text"])], gap=4)
    leaders = [l for l in pg.lines(plot) if (l["x1"] - l["x0"]) < 25 and (l["bottom"] - l["top"]) < 25]

    def ref(text):
        k = norm_job(text)
        if k in net22:
            return net22[k]
        hits = [v for kk, v in net22.items() if k.startswith(kk)]
        assert len(hits) == 1, text
        return hits[0]

    cost = []
    for l in labs:
        anchors = [(l["x0"] - 1, l["y"]), (l["x1"] + 1, l["y"]), ((l["x0"] + l["x1"]) / 2, l["top"] - 3), ((l["x0"] + l["x1"]) / 2, l["bottom"] + 3)]
        for ln in leaders:
            e = [tuple(ln["pts"][0]), tuple(ln["pts"][-1])]
            for a, b in (e, e[::-1]):
                if l["x0"] - 3 <= a[0] <= l["x1"] + 3 and l["top"] - 4 <= a[1] <= l["bottom"] + 4:
                    anchors.append(b)
        target = ref(l["text"])[1]
        cost.append([min(math.hypot(p["x"] - ax, p["y"] - ay) for ax, ay in anchors) + 4 * abs(xa(p["x"]) - target) for p in pts])
    res = assign(cost)
    rows = []
    for l, j in zip(labs, res):
        p = pts[j]
        name, target = ref(l["text"])
        x = xa(p["x"])
        assert abs(x - target) < 1.2, (l["text"], x, target)
        rows.append({"label": l["text"], "role_label_fig_2_2": name, "values": {"x": val(x, "measured"), "y": val(ya(p["y"]), "measured")}})
    d = header(pno, "FIGURE 4.5", chapter=4, section="4.3",
               chart={"kind": "scatter", "x": "x", "y": "y", "unit": "%", "xmin": -50, "xmax": 50, "ymin": -20, "ymax": 30, "trendline": True},
               series=[{"key": "x", "label": "Own net growth (%)"}, {"key": "y", "label": "Average growth of related occupations (%)"}], rows=rows)
    d["note_points"] = (f"The chart plots {len(pts)} roles and labels {len(rows)} declining roles; only the labelled roles are listed. "
                        "Positions are measured from the chart. Each label was paired with its point using distance and the role's net growth in Figure 2.2, which the x-axis shows.")
    return d


FIGURES.append(fig_4_5)


# ---------------------------------------------------------------- 4.2


def fig_4_2():
    """Dot plot: each dot is a job; only the jobs labelled in the report are listed. Counts are measured
    from dot positions; group medians are measured, and printed where the text states them."""
    import math

    from pdfgeom import assign

    pno = 66
    pg = page(pno)
    dark, light = (0.176, 0.337, 0.639), (0.322, 0.569, 1.0)
    text_medians = {("Skills rated important (≥ 3)", "Declining"): (8, "text p.65"), ("Skills rated important (≥ 3)", "Growing"): (13, "text p.65"),
                    ("Skills rated at a high level (≥ 4)", "Declining"): (0, "text p.65")}
    rows, medians = [], []
    for plot, tick_box in [(Box(140, 75, 345, 420), Box(115, 85, 139, 420)), (Box(355, 75, 565, 420), Box(340, 85, 354, 420))]:
        title = [l for l in text_lines(pg.words(Box(plot.x0, 70, plot.x1, 84)), gap=4)][0]["text"]
        ya = make_axis(pg, plot, tick_box, "y")
        pts = circle_centres(pg, plot, 1, 8)
        mid = (plot.x0 + plot.x1) / 2
        labs = [l for l in text_lines([w for w in pg.words(Box(plot.x0, 86, plot.x1, plot.bottom)) if not is_num(w["text"])], gap=4)]
        lines = [l for l in pg.lines(plot) if colour(l.get("stroking_color")) != (0.937, 0.937, 0.937)]
        leaders = [l for l in lines if math.hypot(l["x1"] - l["x0"], l["bottom"] - l["top"]) < 40]
        med_lines = [l for l in lines if l["x1"] - l["x0"] > 60 and abs(l["bottom"] - l["top"]) < 0.5]
        for ml in med_lines:
            grp = "Declining" if (ml["x0"] + ml["x1"]) / 2 < mid else "Growing"
            m = round(ya(ml["top"]), 1)
            t = text_medians.get((title, grp))
            v = val(t[0], "printed", measured=m, where=t[1]) if t else val(m, "measured")
            if t:
                assert abs(t[0] - m) < 0.6, (title, grp, m, t)
            medians.append({"panel": title, "group": grp, "value": v})
        # candidate points, each usable by up to two labels (labels can share a dot position)
        cand = pts + pts
        cost = []
        for l in labs:
            anchors = [(l["x0"] - 1, l["y"]), (l["x1"] + 1, l["y"]), ((l["x0"] + l["x1"]) / 2, l["top"] - 3), ((l["x0"] + l["x1"]) / 2, l["bottom"] + 3)]
            for ln in leaders:
                e = [tuple(ln["pts"][0]), tuple(ln["pts"][-1])]
                for a, b in (e, e[::-1]):
                    if l["x0"] - 4 <= a[0] <= l["x1"] + 4 and l["top"] - 4 <= a[1] <= l["bottom"] + 4:
                        anchors.append(b)
            cost.append([min(math.hypot(p["x"] - ax, p["y"] - ay) for ax, ay in anchors) + (0.5 if i >= len(pts) else 0) for i, p in enumerate(cand)])
        for l, j in zip(labs, assign(cost)):
            p = cand[j]
            assert cost[labs.index(l)][j] < 14, (title, l["text"], cost[labs.index(l)][j])
            grp = "Declining" if near(p["fill"], dark) else "Growing"
            rows.append({"label": l["text"], "panel": title, "group": grp, "values": {"skills": val(ya(p["y"]), "measured")}})
    d = header(pno, "FIGURE 4.2", chapter=4, section="4.1",
               chart={"kind": "dot-groups", "unit": "skills", "groups": ["Declining", "Growing"]},
               series=[{"key": "skills", "label": "Number of skills in a job"}], rows=rows, medians=medians)
    d["note_points"] = "Each dot in the report is one job; only the jobs labelled in the report are listed, with counts measured from the chart."
    return d


FIGURES.append(fig_4_2)


# ---------------------------------------------------------------- 4.7


def fig_4_7():
    pno = 72
    pg = page(pno)
    leg = legend_items(pno, Box(130, 740, 570, 754))
    ser = {slug(l["label"]): l["colour"] for l in leg}
    assert list(ser) == ["declining", "growing-below-median", "growing-above-median"], ser
    cols = [("Very close destinations", 141, 277), ("Close destinations", 285, 421), ("Distant destinations", 428, 564)]
    blocks = [("A. Average declining role in each pathway type", 200, 240, 254), ("Clear pathways", 300, 458, 474),
              ("Stretch pathways", 498, 598, 611), ("Limited pathways", 636, 712, 726)]
    rows = []
    for block, y0, y1, tick_y in blocks:
        labels = [l for l in text_lines([w for w in pg.words(Box(0, y0, 139, y1)) if not is_num(w["text"])], gap=4)]
        for col, x0, x1 in cols:
            ax = make_axis(pg, Box(x0, y0, x1, y1 + 4), Box(x0 - 3, tick_y - 3, x1 + 3, tick_y + 3), "x", grid=False, drop_edges=True)
            segs = [r for r in pg.rects(Box(x0, y0, x1, y1)) if r["height"] > 3]
            for l in labels:
                vals = {}
                for k, c in ser.items():
                    s = [s for s in segs if abs(cy(s) - l["y"]) < 3 and near(colour(s.get("non_stroking_color")), c)]
                    vals[k] = val(sum(ax.length(q["x1"] - q["x0"]) for q in s), "measured")
                row = next((r for r in rows if r["label"] == l["text"] and r["block"] == block), None)
                if row is None:
                    row = {"label": l["text"], "block": block, "panels": {}}
                    rows.append(row)
                row["panels"][col] = vals
    d = header(pno, "FIGURE 4.7", chapter=4, section="4.3",
               chart={"kind": "stacked-panels", "unit": "roles", "panels": [c[0] for c in cols]},
               series=[{"key": k, "label": l["label"]} for k, l in zip(ser, leg)],
               groups=[b[0] for b in blocks], rows=rows)
    d["note_points"] = "Segment lengths are measured from the chart; the report does not print these counts."
    return d


FIGURES.append(fig_4_7)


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
