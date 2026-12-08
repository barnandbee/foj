"""Part I, Introduction + Chapters 1-2: trends and jobs outlook figures."""
from __future__ import annotations

from charts import Axis, Box, cluster, hbars, heat_cells, is_num, make_axis, pval, strip, vbars
from entities import FAMILIES, match_trend
from pdfgeom import circle_centres, colour, cx, cy, figure_header, gridlines, labels_for_rows, near, page, parse_num, source_note, text_of, val

FAM_COL = {
    "tech": (0.573, 0.137, 0.447),
    "geo": (0.91, 0.494, 0.137),
    "demo": (0.902, 0.196, 0.161),
    "macro": (0.039, 0.506, 0.769),
    "climate": (0.0, 0.522, 0.314),
}
FAM_LIGHT = {
    "tech": (0.827, 0.655, 0.78),
    "geo": (0.965, 0.796, 0.655),
    "demo": (0.961, 0.678, 0.663),
    "macro": (0.616, 0.804, 0.906),
    "climate": (0.6, 0.808, 0.725),
}


def header(pno, label, **kw):
    h = figure_header(pno, label)
    # only Source/Note lines below this figure's label (some pages carry two figures)
    sn = source_note(pno, after_y=h["top"] - 2)
    kind, num = label.split(" ", 1)
    fid = ("fig-" if kind == "FIGURE" else "tab-" if kind == "TABLE" else "box-") + num.lower().replace(".", "-")
    d = {
        "id": fid,
        "ref": kind.title() + " " + num,
        "page": pno,
        "title": h["title"],
        "subtitle": h["subtitle"],
        "source": sn.get("source", ""),
        "note": sn.get("note", ""),
    }
    d.update(kw)
    return d


def diverging_axis(pg, plot, tick_box):
    """Axis whose tick labels are unsigned on the negative side (e.g. '20M 10M 0 10M 20M')."""
    ticks = []
    for w in pg.words(tick_box):
        if is_num(w["text"]):
            ticks.append((cx(w), abs(parse_num(w["text"]))))
    ticks.sort()
    zero_x = next(x for x, v in ticks if v == 0)
    ticks = [(x, -v if x < zero_x else v) for x, v in ticks]
    g = gridlines(pg, Box(plot.x0 - 3, plot.top - 3, plot.x1 + 3, plot.bottom + 3), "v")
    snapped = []
    for x, v in ticks:
        gg = min(g, key=lambda q: abs(q - x)) if g else x
        snapped.append((gg if abs(gg - x) < 12 else x, v))
    ax = Axis(snapped)
    assert ax.resid < 0.6, (pg.pno, snapped, ax.resid)
    return ax


def column(pno, box, rows_y, tol=3):
    """Printed numbers in a column, keyed to the nearest row."""
    pg = page(pno)
    out = {}
    for w in pg.words(box):
        if not is_num(w["text"]):
            continue
        y = cy(w)
        best = min(rows_y, key=lambda r: abs(r - y))
        if abs(best - y) <= tol:
            out[best] = w["text"]
    return out


# ---------------------------------------------------------------- Chapter 1


def fig_1_1():
    rows, ax = hbars(13, Box(250, 100, 562, 395), Box(0, 100, 249, 395), FAM_COL, tick_box=Box(240, 400, 565, 410))
    out = []
    for r in rows:
        fam = next(iter(r["values"]))
        out.append({"label": r["label"], "entity": match_trend(r["label"]), "group": FAMILIES[fam], "values": {"share": r["values"][fam]}})
    return header(13, "FIGURE 1.1", chapter=1, section="1.1", chart={"kind": "bar", "unit": "%", "max": 80},
                  series=[{"key": "share", "label": "Share of employers surveyed"}], groups=list(FAMILIES.values()), rows=out)


def fig_1_2():
    from entities import trend_entities
    pg = page(14)
    ax = Axis([(142.89, -100), (247.26, -50), (351.62, 0), (455.89, 50), (560.26, 100)])
    series = {"positive": list(FAM_COL.values()), "negative": list(FAM_LIGHT.values())}
    rows, _ = hbars(14, Box(142, 340, 562, 740), Box(0, 340, 141, 740), series, axis=ax)
    dots = circle_centres(pg, Box(140, 340, 580, 740))
    fam_of = {t["id"]: t["family"] for t in trend_entities()}
    out = []
    for r in rows:
        d = min(dots, key=lambda d: abs(d["y"] - r["y"]))
        assert abs(d["y"] - r["y"]) < 2
        ent = match_trend(r["label"])
        out.append({
            "label": r["label"],
            "entity": ent,
            "group": fam_of[ent],
            "values": {
                "positive": r["values"]["positive"],
                "negative": r["values"]["negative"],
                "net": val(ax(d["x"]), "measured", 0),
            },
        })
    return header(14, "FIGURE 1.2", chapter=1, section="1.1", chart={"kind": "diverging", "unit": "%", "min": -100, "max": 100, "dot": "net"},
                  series=[{"key": "negative", "label": "Negative impact", "side": "left"}, {"key": "positive", "label": "Positive impact", "side": "right"}, {"key": "net", "label": "Net impact", "mark": "dot"}],
                  groups=list(FAMILIES.values()), rows=out)


def fig_1_3():
    cols, ax = vbars(18, Box(140, 470, 580, 730), {"ageing": (0.322, 0.569, 1.0), "growing": (0.149, 0.29, 0.6)}, tick_box=Box(100, 480, 140, 735))
    groups = ["High income", "Upper-middle income", "Low- and lower-middle income"]
    rows = []
    for i, g in enumerate(groups):
        pair = cols[i * 2: i * 2 + 2]
        rows.append({"label": g, "values": {c["series"]: c["value"] for c in pair}})
    return header(18, "FIGURE 1.3", chapter=1, section="1.3", chart={"kind": "column", "unit": "%", "max": 40},
                  series=[{"key": "ageing", "label": "Ageing and declining working-age populations", "entity": match_trend("Ageing and declining working-age populations")},
                          {"key": "growing", "label": "Growing working-age and youth populations", "entity": match_trend("Growing working-age and youth populations")}],
                  rows=rows)


def fig_1_4():
    pg = page(21)
    cols, ax = vbars(21, Box(140, 95, 560, 330), {"combo": (0.498, 0.51, 0.541), "other": (0.804, 0.804, 0.804)}, tick_box=Box(110, 90, 135, 335), min_w=8)
    # combination matrix squares below the bars
    fam_rows = [("tech", 336.0), ("demo", 348.0), ("macro", 360.0), ("geo", 372.0), ("climate", 384.0)]
    squares = [r for r in pg.rects(Box(140, 335, 560, 395)) if 4 < r["width"] < 9]
    row_ys = cluster([cy(s) for s in squares], 2)
    fam_order = ["tech", "demo", "macro", "geo", "climate"]
    rows = []
    for c in cols:
        if c["series"] == "other":
            combo = None
        else:
            combo = []
            for fam, ry in zip(fam_order, row_ys):
                sq = [s for s in squares if abs(cx(s) - c["x"]) < 4 and abs(cy(s) - ry) < 2]
                if sq and near(colour(sq[0].get("non_stroking_color")), FAM_COL[fam], 0.03):
                    combo.append(FAMILIES[fam])
        label = "All other combinations" if combo is None else " + ".join(combo)
        rows.append({"label": label, "families": combo, "values": {"share": c["value"]}})
    # side table: share selecting N macrofamilies
    side = []
    nums = sorted([(cy(w), w["text"]) for w in pg.words(Box(205, 430, 230, 490)) if is_num(w["text"])])
    labels = ["5 macrofamilies", "4 macrofamilies", "3 macrofamilies", "2 macrofamilies", "1 macrofamily"]
    for lab, (_, t) in zip(labels, nums):
        side.append({"label": lab, "values": {"share": pval(t)}})
    return header(21, "FIGURE 1.4", chapter=1, section="1.6", chart={"kind": "combo-columns", "unit": "%", "max": 12, "matrix": list(FAMILIES.values())},
                  series=[{"key": "share", "label": "Share of employers surveyed selecting each combination"}], rows=rows,
                  extra={"title": "Share selecting:", "rows": side})


# ---------------------------------------------------------------- Chapter 2

# Values for Figure 2.2 roles stated as numbers in the body text on p22 (verbatim).
TEXT_2_2 = {
    "Security management specialists": 44, "Process automation specialists": 43, "AI and machine learning specialists": 38,
    "Internet of things specialists": 35, "Data warehousing specialists": 35, "Big data specialists": 31,
    "Data analysts and scientists": 25, "Information security analysts": 34, "Mathematicians, actuaries and statisticians": 33,
    "Full stack engineers": 32, "Broadcasting technicians": 29, "Nurses": 33,
    "Postal workers": -30, "Data entry clerks": -26, "Material-recording and stock-keeping clerks": -25,
    "Cashiers": -16, "Telemarketers": -14, "Web developers": -22, "Software testers": -16,
}


def fig_2_2():
    pg = page(24)
    CRE, DIS = (0.259, 0.431, 0.831), (0.702, 0.773, 0.933)
    out = []
    for gx0, gx1, lx0, lx1 in [(140, 295, 0, 141), (410, 565, 300, 410)]:
        plot = Box(gx0 - 2, 90, gx1 + 2, 772)
        rows, ax = hbars(24, plot, Box(lx0, 90, lx1, 772), {"creation": CRE, "displacement": DIS}, tick_box=Box(gx0 - 15, 770, gx1 + 15, 782))
        dots = circle_centres(pg, plot)
        for r in rows:
            d = min(dots, key=lambda d: abs(d["y"] - r["y"]))
            assert abs(d["y"] - r["y"]) < 2
            vals = dict(r["values"])
            vals.setdefault("creation", val(0.0, "measured"))
            vals.setdefault("displacement", val(0.0, "measured"))
            net_m = round(ax(d["x"]), 1)
            label = r["label"]
            key = label.rstrip("*").strip()
            if key in TEXT_2_2:
                vals["net"] = val(TEXT_2_2[key], "printed", measured=net_m, where="text p.22")
            else:
                vals["net"] = val(net_m, "measured")
            out.append({"label": label, "values": vals})
    return header(24, "FIGURE 2.2", chapter=2, section="2.1", chart={"kind": "diverging", "unit": "%", "min": -40, "max": 60, "dot": "net", "sort": "net"},
                  series=[{"key": "displacement", "label": "Job displacement", "side": "left"}, {"key": "creation", "label": "Job creation", "side": "right"}, {"key": "net", "label": "Projected net growth", "mark": "dot"}],
                  rows=out)


def fig_2_1():
    pg = page(23)
    out = []
    for panel, (top, bottom, tick_y, col) in {"growing": (180, 360, 366, (0.322, 0.569, 1.0)), "declining": (420, 600, 607, (0.149, 0.29, 0.6))}.items():
        plot = Box(140, top, 562, bottom)
        g = gridlines(pg, plot, "v")
        ax = Axis([(143.14, -40), (226.54, -20), (309.84, 0), (393.14, 20), (476.54, 40), (559.84, 60)])
        rows, _ = hbars(23, plot, Box(0, top, 139, bottom), {"net": [(0.322, 0.569, 1.0), (0.149, 0.29, 0.6)]}, axis=ax)
        for r in rows:
            sg = r["_segs"][0]
            v = ax(sg["x1"]) if ax(sg["x1"]) > 0.5 else ax(sg["x0"])
            key = r["label"].strip()
            vv = val(TEXT_2_2[key], "printed", measured=round(v, 1), where="text p.22") if key in TEXT_2_2 else val(v, "measured")
            out.append({"label": r["label"], "panel": "Top fastest growing jobs" if panel == "growing" else "Top fastest declining jobs", "values": {"net": vv}})
    return header(23, "FIGURE 2.1", chapter=2, section="2.1", chart={"kind": "bar-panels", "unit": "%", "min": -40, "max": 60},
                  series=[{"key": "net", "label": "Net growth (%)"}], rows=out)


# Absolute numbers stated in the body text on p25 (millions, verbatim).
TEXT_2_3 = {
    "Agricultural workers": 12, "Construction trades workers": 10, "Nurses": 8, "Gardeners, horticultural and nursery workers": 8,
    "Fishing and hunting workers": 3, "Food and beverage serving workers": 7, "Food processing workers": 4,
    "Social work and counselling professionals": 5, "Health technologists and technicians": 4, "Personal care workers": 4,
    "Primary school and early childhood teachers": 2, "Cashiers": -11, "Material-recording and stock-keeping clerks": -5,
    "Administrative assistants": -5,
}


def fig_2_3():
    pg = page(26)
    ax = Axis([(142.89, -15), (212.5, -10), (282.01, -5), (351.62, 0), (421.13, 5), (490.75, 10), (560.26, 15)])
    out = []
    for panel, (top, bottom) in {"Top largest growing jobs": (100, 285), "Top largest declining jobs": (340, 525)}.items():
        rows, _ = hbars(26, Box(140, top, 562, bottom), Box(0, top, 139, bottom), {"net": [(0.322, 0.569, 1.0), (0.149, 0.29, 0.6)]}, axis=ax)
        for r in rows:
            sg = r["_segs"][0]
            v = ax(sg["x1"]) if ax(sg["x1"]) > 0.05 else ax(sg["x0"])
            key = r["label"]
            vv = val(TEXT_2_3[key], "printed", measured=round(v, 1), where="text p.25") if key in TEXT_2_3 else val(v, "measured")
            out.append({"label": r["label"], "panel": panel, "values": {"net": vv}})
    return header(26, "FIGURE 2.3", chapter=2, section="2.1", chart={"kind": "bar-panels", "unit": "M", "min": -15, "max": 15},
                  series=[{"key": "net", "label": "Millions of jobs created / displaced"}], rows=out)


def fig_2_4():
    # Waffle chart: values are printed in the figure subtitle.
    rows = [
        {"label": "Jobs created", "values": {"m": val(217, "printed")}},
        {"label": "Jobs displaced", "values": {"m": val(128, "printed")}},
        {"label": "Net employment increase", "values": {"m": val(89, "printed")}},
    ]
    stats = [
        {"label": "Labour-market churn", "value": val(23, "printed"), "unit": "%"},
        {"label": "Net employment increase", "value": val(6, "printed"), "unit": "%"},
        {"label": "Formal economy jobs covered by the Future of Jobs Survey dataset", "value": val(1.48, "printed"), "unit": "bn"},
    ]
    return header(27, "FIGURE 2.4", chapter=2, section="2.2", chart={"kind": "stats", "unit": "M"}, series=[{"key": "m", "label": "Millions of jobs"}], rows=rows, stats=stats)


def trend_jobs_fig(pno, label, plot, label_box, fams, net_box, churn_box=None, section="2.3", rows_override=None, tick_box=None, vx1=None):
    pg = page(pno)
    tick_box = tick_box or Box(plot.x0 - 15, plot.bottom + 2, plot.x1 + 15, plot.bottom + 14)
    ax = diverging_axis(pg, plot, tick_box)
    cre = [FAM_COL[f] for f in fams]
    dis = [FAM_LIGHT[f] for f in fams]
    if rows_override:
        cre += [rows_override[0]]
        dis += [rows_override[1]]
    rows, _ = hbars(pno, plot, label_box, {"creation": cre, "displacement": dis}, axis=ax, value_box=Box(plot.x0 - 40, plot.top, vx1 or (plot.x1 - 12), plot.bottom))
    ys = [r["y"] for r in rows]
    net = column(pno, net_box, ys)
    churn = column(pno, churn_box, ys) if churn_box else {}
    out = []
    for r in rows:
        v = dict(r["values"])
        if r["y"] in net:
            v["net"] = pval(net[r["y"]])
        if r["y"] in churn:
            v["churn"] = pval(churn[r["y"]])
        lab = r["label"]
        ent = None
        try:
            ent = match_trend(lab)
        except KeyError:
            pass
        row = {"label": lab, "values": v}
        if ent and len(fams) > 0 and "Not attributed" not in lab and pno != 28:
            row["entity"] = ent
        out.append(row)
    if pno != 28:
        # A label drawn as vector outlines (not text) is filled by elimination, only if exactly one
        # trend of the family is unaccounted for.
        from entities import TRENDS, trend_id
        missing = [r for r in out if not r["label"].strip()]
        if missing:
            used = {r.get("entity") for r in out}
            left = [full for full, fam, short in TRENDS if fam in fams and trend_id(full) not in used]
            assert len(missing) == 1 and len(left) == 1, (pno, left)
            missing[0]["label"] = left[0]
            missing[0]["entity"] = trend_id(left[0])
            missing[0]["label_note"] = "Label drawn as an image in the PDF; identified as the only remaining trend in this family."
    return out


def fig_2_5():
    plot = Box(142, 312, 514, 395)
    rows = trend_jobs_fig(28, "FIGURE 2.5", plot, Box(0, 312, 141, 395), list(FAM_COL), Box(530, 315, 550, 395), Box(565, 315, 585, 395),
                          rows_override=((0.498, 0.51, 0.541), (0.8, 0.804, 0.816)), tick_box=Box(130, 405, 525, 416), vx1=520)
    for r in rows:
        if r["label"] in FAMILIES.values():
            r["group"] = r["label"]
    return header(28, "FIGURE 2.5", chapter=2, section="2.3", chart={"kind": "diverging", "unit": "M", "min": -60, "max": 80, "columns": ["net", "churn"]},
                  series=[{"key": "displacement", "label": "Projected job displacement", "side": "left"}, {"key": "creation", "label": "Projected job creation", "side": "right"},
                          {"key": "net", "label": "Net job creation", "column": True}, {"key": "churn", "label": "Gross churn", "column": True}], rows=rows)


def _trend_fig(pno, label, plot, fams, section="2.3"):
    rows = trend_jobs_fig(pno, label, plot, Box(0, plot.top, plot.x0 - 2, plot.bottom), fams, Box(548, plot.top, 580, plot.bottom), vx1=549)
    lo = min(r["values"].get("displacement", {"v": 0})["v"] for r in rows)
    return header(pno, label, chapter=2, section=section, chart={"kind": "diverging", "unit": "M", "columns": ["net"]},
                  series=[{"key": "displacement", "label": "Projected job displacement", "side": "left"}, {"key": "creation", "label": "Projected job creation", "side": "right"},
                          {"key": "net", "label": "Net job creation", "column": True}], rows=rows)


# Creation/displacement stated in the body text on p29 (millions, verbatim).
TEXT_2_6 = {
    "trend:gen-ai": {"creation": 19, "displacement": 18},
    "trend:digital-infrastructure": {"creation": 13, "displacement": 8},
    "trend:robotics-automation": {"creation": 10, "displacement": 9},
}


def fig_2_6():
    d = _trend_fig(29, "FIGURE 2.6", Box(142, 488, 562, 600), ["tech"])
    for r in d["rows"]:
        for k, v in TEXT_2_6.get(r.get("entity"), {}).items():
            m = r["values"][k]
            r["values"][k] = {"v": v, "src": "printed", "t": f"{v}M", "measured": m["v"], "where": "text p.29"}
    return d


def fig_2_7():
    return _trend_fig(31, "FIGURE 2.7", Box(142, 108, 562, 162), ["demo"])


def fig_2_8():
    return _trend_fig(32, "FIGURE 2.8", Box(142, 108, 562, 185), ["geo"])


def fig_2_9():
    return _trend_fig(33, "FIGURE 2.9", Box(142, 108, 562, 150), ["climate"])


def fig_2_10():
    return _trend_fig(33, "FIGURE 2.10", Box(142, 545, 562, 588), ["macro"])


FIGURES = [fig_1_1, fig_1_2, fig_1_3, fig_1_4, fig_2_1, fig_2_2, fig_2_3, fig_2_4, fig_2_5, fig_2_6, fig_2_7, fig_2_8, fig_2_9, fig_2_10]
