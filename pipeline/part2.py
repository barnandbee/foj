"""Part II: economy, region, industry and industry-cluster profiles (pp.119-339).

All 109 profiles use one two-page template with every chart at a fixed position, so each chart is read
from a fixed box and checked: row counts, ranks, axis ticks, and printed values against the geometry
that draws them.

Values follow the same rules as Part I (see pdfgeom):
  printed   numbers printed on the page (net differences, headline shares, upskilling shares)
  measured  bar ends and marker centres against the chart's own 0-100 track or printed tick axis

    python3 part2.py              # write site/public/data/profiles.json
    python3 part2.py 119 230      # print the profiles starting on these pages
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import defaultdict

from charts import pval
from pdfgeom import OUT_DIR, Box, colour, cx, cy, is_num, near, page, slug

FIRST, LAST = 119, 339
TYPES = {"Economy": "economy", "Region": "region", "Industry": "industry", "Industry cluster": "cluster"}
HEADER_RE = re.compile(r"^(.*?)\s*(Economy|Region|Industry cluster|Industry) profile$")
GREY = (0.922, 0.922, 0.922)
WHITE = (1.0, 1.0, 1.0)
ORANGE = (1.0, 0.584, 0.0)
# User Guide, pp.115-117: every profile chart has this source and period
SOURCE = {"source": "World Economic Forum, Future of Jobs Survey", "period": "2026", "page": 115}

# The PDF's font for one subtitle encodes "q" as a digit ("re6uired"); restored when reading text.
Q_FAULT = re.compile(r"\bre\duired\b")


def text_in(pg, box: Box) -> str:
    """Verbatim text of a box, lines joined (line-end hyphens kept, as in report_text)."""
    raw = pg.p.within_bbox((box.x0, box.top, box.x1, box.bottom)).extract_text(x_tolerance=1.5) or ""
    s = ""
    for ln in raw.split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        if not s:
            s = ln
        elif s.endswith("-") and not s.endswith(" -"):
            s += ln
        else:
            s += " " + ln
    s = re.sub(r"\s+", " ", s).strip()
    return Q_FAULT.sub("required", s)


def words_text(ws) -> str:
    ws = sorted(ws, key=lambda w: (round(w["top"]), w["x0"]))
    return Q_FAULT.sub("required", re.sub(r"\s+", " ", " ".join(w["text"] for w in ws)).strip())


def label_in(pg, x0, x1, top, bottom) -> str:
    """Label words whose left edge lies in [x0, x1) and top in [top, bottom], via the page's text flow."""
    ws = [w for w in pg.words() if x0 <= w["x0"] < x1 and top <= w["top"] <= bottom]
    if not ws:
        return ""
    lo = min(w["top"] for w in ws) - 0.5
    hi = max(w["bottom"] for w in ws) + 0.5
    left = min(w["x0"] for w in ws) - 0.5
    right = max(w["x1"] for w in ws) + 0.5
    return text_in(pg, Box(left, lo, right, hi))


def measured(v, **extra):
    out = {"v": round(v, 1) + 0.0, "src": "measured"}
    out.update(extra)
    return out


def unique_curves(pg, box: Box):
    """Marker curves in a box, duplicates (fill + stroke passes) merged: [{x, y, d, fill}]."""
    seen = []
    for c in pg.curves(box):
        x, y, d = cx(c), cy(c), c["x1"] - c["x0"]
        fill = colour(c.get("non_stroking_color")) if c.get("fill") else None
        if d < 2.5 or d > 7:
            continue
        if any(abs(s["x"] - x) < 0.3 and abs(s["y"] - y) < 0.3 and abs(s["d"] - d) < 0.3 for s in seen):
            continue
        seen.append({"x": x, "y": y, "d": d, "fill": fill})
    return seen


def is_diamond(m):
    return m["d"] > 4.2 and near(m["fill"], WHITE)


def legend(pg, box: Box):
    """Colour -> label for a legend box: markers (6pt squares or 3.5pt dots) each followed by their label."""
    marks = []
    for r in pg.rects(box):
        if 4 < r["width"] < 8 and 4 < r["height"] < 8:
            marks.append({"x0": r["x0"], "x1": r["x1"], "top": r["top"], "fill": colour(r["non_stroking_color"])})
    for m in unique_curves(pg, box):
        marks.append({"x0": m["x"] - m["d"] / 2, "x1": m["x"] + m["d"] / 2, "top": m["y"] - 3,
                      "fill": None if is_diamond(m) else m["fill"]})
    ws = [w for w in pg.words(box) if w["text"] != "Legend"]
    out = {}
    lines = sorted({round(m["top"]) for m in marks})
    for ln in lines:
        row = sorted([m for m in marks if abs(m["top"] - ln) < 2], key=lambda m: m["x0"])
        for i, m in enumerate(row):
            if m["fill"] is None:
                continue
            nxt = row[i + 1]["x0"] if i + 1 < len(row) else box.x1
            lab = [w for w in ws if m["x1"] - 0.5 <= w["x0"] < nxt and abs(w["top"] - m["top"]) < 4]
            out[m["fill"]] = words_text(lab)
    return out


def match_colour(fill, table):
    for k, v in table.items():
        if near(fill, k, 0.01):
            return v
    return None


# ---------------------------------------------------------------- page 1


TREND_ROW0, TREND_PITCH = 228.8, 24.0
TREND_COLS = [  # label x range, rank / net / global-net x centres, rows, first rank
    {"x": (30, 300), "rank": 45, "net": 264, "glo": 287, "n": 13, "first": 1},
    {"x": (300, 580), "rank": 313.5, "net": 533, "glo": 555, "n": 12, "first": 14},
]


def trends(pg, problems):
    out = []
    for col in TREND_COLS:
        for k in range(col["n"]):
            t = TREND_ROW0 + k * TREND_PITCH
            row_ws = [w for w in pg.words() if col["x"][0] <= w["x0"] < col["x"][1] and abs(w["top"] - t) < 1.5]
            nums = {}
            for w in row_ws:
                if not is_num(w["text"]):
                    continue
                c = cx(w)
                key = min(("rank", "net", "glo"), key=lambda kk: abs(col[kk] - c))
                if abs(col[key] - c) < 9:
                    nums[key] = w["text"]
            rank = col["first"] + k
            if nums.get("rank") != str(rank):
                problems.append(f"p{pg.pno} trend row {rank}: rank reads {nums.get('rank')}")
            tracks = [r for r in pg.rects(Box(col["x"][0], t - 1, col["x"][1], t + 8), fill=GREY) if r["width"] > 100]
            if len(tracks) != 1:
                problems.append(f"p{pg.pno} trend row {rank}: {len(tracks)} tracks")
                continue
            tr = tracks[0]
            x0, w = tr["x0"], tr["x1"] - tr["x0"]
            bars = [r for r in pg.rects(Box(x0 - 1, t - 1, tr["x1"] + 1, t + 8))
                    if not near(colour(r["non_stroking_color"]), GREY) and abs(r["x0"] - x0) < 0.3 and r["height"] > 3]
            marks = [m for m in unique_curves(pg, Box(x0 - 4, t - 1, tr["x1"] + 4, t + 8)) if is_diamond(m)]
            if len(bars) > 1 or len(marks) != 1:
                problems.append(f"p{pg.pno} trend row {rank}: {len(bars)} bars, {len(marks)} diamonds")
                continue
            label = label_in(pg, col["x"][0], col["x"][1], t - 19, t - 1)
            row = {
                "rank": rank,
                "label": label,
                "share": measured((bars[0]["x1"] - x0) / w * 100) if bars else measured(0, nobar=True),
                "global": measured((marks[0]["x"] - x0) / w * 100),
                "net": pval(nums["net"]) if "net" in nums else None,
                "global_net": pval(nums["glo"]) if "glo" in nums else None,
            }
            if not label or row["net"] is None or row["global_net"] is None:
                problems.append(f"p{pg.pno} trend row {rank}: incomplete {row}")
            out.append(row)
    shares = [r["share"]["v"] for r in out]
    if any(b > a + 0.3 for a, b in zip(shares, shares[1:])):
        problems.append(f"p{pg.pno} trends not in share order: {shares}")
    return out


def headline(pg, box: Box, pattern, problems, what):
    """A printed headline such as '15% of roles ... (global 23%)' -> (text, value, global value)."""
    s = text_in(pg, box)
    m = re.match(pattern, s)
    if not m:
        problems.append(f"p{pg.pno} {what}: cannot read {s!r}")
        return None
    return {"text": s, "value": pval(m.group(1)), "global": pval(m.group(2))}


CHURN_RE = r"^(\d+%) of roles are set to structurally shift by 2032 \(global (\d+%)\)$"
DISRUPT_RE = r"^(\d+%) of today’s workers’ core skills are expected to be disrupted by 2032 \(global (\d+%)\)$"
WFSIZE_RE = r"^(\d+%) of employers expect workforce size to increase \(global (\d+%)\)$"
HC_RE = r"^(\d+%) of employers rate human capital constraints as high or very high importance \(global (\d+%)\)$"

ROLES_BOX = Box(135, 598, 580, 716)


def roles(pg, problems):
    """Key roles: creation and displacement bars on the printed tick axis, printed net and global net."""
    tick_ws = [w for w in pg.words(Box(140, 600, 520, 608)) if is_num(w["text"])]
    ticks = sorted((float(w["text"].replace("−", "-")), cx(w)) for w in tick_ws)
    tracks = sorted([r for r in pg.rects(ROLES_BOX, fill=GREY) if r["width"] > 200], key=lambda r: r["top"])
    if len(ticks) < 3 or not tracks:
        problems.append(f"p{pg.pno} roles: ticks {ticks} tracks {len(tracks)}")
        return [], None
    tx0, tx1 = tracks[0]["x0"], tracks[0]["x1"]
    vmin, vmax = ticks[0][0], ticks[-1][0]
    k = (tx1 - tx0) / (vmax - vmin)
    zero = tx0 - vmin * k
    # end labels are drawn inside the track ends; interior labels sit on their values
    resid = max(abs(tx0 + (v - vmin) * k - x) for v, x in ticks[1:-1])
    if resid > 0.6:
        problems.append(f"p{pg.pno} roles: tick residual {resid:.2f}")
    axis = {"min": vmin, "max": vmax, "ticks": [v for v, _ in ticks]}
    out = []
    for tr in tracks:
        t = tr["top"]
        if abs(tr["x0"] - tx0) > 0.3 or abs(tr["x1"] - tx1) > 0.3:
            problems.append(f"p{pg.pno} roles: track moved at {t}")
        band = Box(tx0 - 5, t - 1.5, tx1 + 5, t + 7.5)
        rs = [r for r in pg.rects(band) if r["height"] > 3 and not near(colour(r["non_stroking_color"]), GREY)]
        cre = [r for r in rs if abs(r["x0"] - zero) < 0.3 and not near(colour(r["non_stroking_color"]), ORANGE)]
        dis = [r for r in rs if abs(r["x1"] - zero) < 0.3 and near(colour(r["non_stroking_color"]), ORANGE)]
        lines = [l for l in pg.lines(band) if abs(l["x0"] - l["x1"]) < 0.2 and l["bottom"] - l["top"] > 5]
        marks = [m for m in unique_curves(pg, band) if is_diamond(m)]
        nums = [w for w in pg.words(Box(520, t - 2, 562, t + 4)) if is_num(w["text"])]
        net_w = [w for w in nums if cx(w) < 540]
        glo_w = [w for w in nums if cx(w) > 545]
        # a role with no global benchmark has neither a diamond nor a printed global value (e.g. Aviation p255)
        if len(cre) > 1 or len(dis) > 1 or len(lines) != 1 or len(net_w) != 1 or len(marks) != len(glo_w) or len(marks) > 1:
            problems.append(f"p{pg.pno} roles row at {t:.1f}: cre {len(cre)} dis {len(dis)} lines {len(lines)} "
                            f"marks {len(marks)} nums {[w['text'] for w in nums]}")
            continue
        c = (cre[0]["x1"] - zero) / k if cre else 0.0
        d = (zero - dis[0]["x0"]) / k if dis else 0.0
        row = {
            "label": label_in(pg, 140, 520, t - 10, t - 1),
            "creation": measured(c),
            "displacement": measured(d),
            "net": pval(net_w[0]["text"]),
            "global_net": pval(glo_w[0]["text"]) if glo_w else None,
            "net_marker": measured((lines[0]["x0"] - zero) / k),
            "global_marker": measured((marks[0]["x"] - zero) / k) if marks else None,
        }
        # the printed net must agree with the bars and the line that draw it
        checks = [("net", c - d), ("net", row["net_marker"]["v"])]
        if marks:
            checks.append(("global_net", row["global_marker"]["v"]))
        for key, m in checks:
            if abs(row[key]["v"] - m) > 0.75:
                problems.append(f"p{pg.pno} role {row['label']}: printed {key} {row[key]['t']} vs drawn {m:.2f}")
        if not row["label"]:
            problems.append(f"p{pg.pno} roles row at {t:.1f}: no label")
        out.append(row)
    nets = [r["net"]["v"] for r in out]
    if nets != sorted(nets, reverse=True):
        problems.append(f"p{pg.pno} roles not in net order: {nets}")
    return out, axis


def page1(pno, problems):
    pg = page(pno)
    notable = " ".join(s for s in (text_in(pg, Box(30, 82, 300, 140)), text_in(pg, Box(300, 82, 580, 140))) if s)
    rows, axis = roles(pg, problems)
    return {
        "notable": notable,
        "trends": trends(pg, problems),
        "churn": headline(pg, Box(30, 562, 135, 590), CHURN_RE, problems, "churn"),
        "roles": rows,
        "roles_axis": axis,
    }


# ---------------------------------------------------------------- page 2


def bar_rows(pg, box: Box, cats, problems, what, label_depth=9.5):
    """Ranked 0-100 bars on grey tracks with a white diamond for the global share."""
    tracks = sorted([r for r in pg.rects(box, fill=GREY) if r["width"] > 100], key=lambda r: r["top"])
    out = []
    for tr in tracks:
        t, x0, w = tr["top"], tr["x0"], tr["x1"] - tr["x0"]
        band = Box(x0 - 4, t - 1, tr["x1"] + 4, t + 7.5)
        bars = [r for r in pg.rects(band) if r["height"] > 3 and abs(r["x0"] - x0) < 0.3
                and not near(colour(r["non_stroking_color"]), GREY)]
        marks = [m for m in unique_curves(pg, band) if is_diamond(m)]
        if len(bars) > 1 or len(marks) != 1:
            problems.append(f"p{pg.pno} {what} row at {t:.1f}: {len(bars)} bars, {len(marks)} diamonds")
            continue
        row = {
            "label": label_in(pg, x0 - 2, tr["x1"], t - label_depth, t - 1),
            "share": measured((bars[0]["x1"] - x0) / w * 100) if bars else measured(0, nobar=True),
            "global": measured((marks[0]["x"] - x0) / w * 100),
        }
        if cats is not None:
            row["category"] = match_colour(colour(bars[0]["non_stroking_color"]), cats) if bars else None
            if row["category"] is None:
                problems.append(f"p{pg.pno} {what} {row['label']}: unknown category colour")
        if not row["label"]:
            problems.append(f"p{pg.pno} {what} row at {t:.1f}: no label")
        out.append(row)
    shares = [r["share"]["v"] for r in out]
    if any(b > a + 0.3 for a, b in zip(shares, shares[1:])):
        problems.append(f"p{pg.pno} {what} not in share order: {shares}")
    return out


def dot_rows(pg, box: Box, cats, problems, what):
    """Ranked strategies: a coloured dot (category) for the profile and a white diamond for the global share."""
    axis = [l for l in pg.lines(box) if abs(l["top"] - l["bottom"]) < 0.2 and l["x1"] - l["x0"] > 200
            and near(colour(l.get("stroking_color")), (0.329, 0.337, 0.357))]
    rules = sorted([l for l in pg.lines(box) if abs(l["top"] - l["bottom"]) < 0.2 and l["x1"] - l["x0"] > 200
                    and near(colour(l.get("stroking_color")), (0.0, 0.0, 0.0)) and l["top"] > axis[0]["top"] + 5],
                   key=lambda l: l["top"]) if axis else []
    if len(axis) != 1 or len(rules) != 3:
        problems.append(f"p{pg.pno} {what}: axis {len(axis)} rows {len(rules)}")
        return []
    x0, w = axis[0]["x0"], axis[0]["x1"] - axis[0]["x0"]
    out = []
    for ru in rules:
        y = ru["top"]
        ms = unique_curves(pg, Box(x0 - 4, y - 3, x0 + w + 4, y + 3))
        dia = [m for m in ms if is_diamond(m)]
        dot = [m for m in ms if not is_diamond(m) and m["fill"]]
        if len(dia) != 1 or len(dot) != 1:
            problems.append(f"p{pg.pno} {what} row at {y:.1f}: {len(dot)} dots, {len(dia)} diamonds")
            continue
        row = {
            "label": label_in(pg, x0 - 2, x0 + w, y - 11, y - 3),
            "share": measured((dot[0]["x"] - x0) / w * 100),
            "global": measured((dia[0]["x"] - x0) / w * 100),
            "category": match_colour(dot[0]["fill"], cats),
        }
        if row["category"] is None or not row["label"]:
            problems.append(f"p{pg.pno} {what} row at {y:.1f}: {row}")
        out.append(row)
    shares = [r["share"]["v"] for r in out]
    if any(b > a + 0.3 for a, b in zip(shares, shares[1:])):
        problems.append(f"p{pg.pno} {what} not in share order: {shares}")
    return out


def upskilling(pg, name, problems):
    """Four printed pairs (profile, global) under the four category squares.

    The header line starts with the profile name, which can run into the first category label
    (the long Government cluster name overprints "No"): the name's characters come first in the
    content stream, so they are dropped by count before the labels are read.
    """
    squares = sorted([r for r in pg.rects(Box(140, 262, 580, 335), fill=GREY) if r["width"] > 50], key=lambda r: r["x0"])
    chars = [c for c in pg.p.chars if 242 < c["top"] < 248 and c["text"].strip()]
    target, got, skip = re.sub(r"\s", "", name), "", 0
    while skip < len(chars) and len(got) < len(target):  # ligatures ("fi") are one char with two letters
        got += unicodedata.normalize("NFKC", chars[skip]["text"])
        skip += 1
    if got != target:
        problems.append(f"p{pg.pno} upskilling: header does not start with the profile name")
    chars = chars[skip:]
    nums = sorted([w for w in pg.words(Box(150, 252, 560, 262)) if is_num(w["text"])], key=lambda w: w["x0"])
    if len(squares) != 4 or len(nums) != 8:
        problems.append(f"p{pg.pno} upskilling: {len(squares)} squares, {len(nums)} numbers")
        return []
    out = []
    for sq, (a, b) in zip(squares, zip(nums[::2], nums[1::2])):
        cs = sorted([c for c in chars if sq["x0"] - 30 <= c["x0"] < sq["x1"] + 30], key=lambda c: c["x0"])
        label = ""
        for i, c in enumerate(cs):
            if i and c["x0"] - cs[i - 1]["x1"] > 1.2:
                label += " "
            label += c["text"]
        out.append({"label": Q_FAULT.sub("required", label), "share": pval(a["text"]), "global": pval(b["text"])})
    total = sum(r["share"]["v"] for r in out)
    if abs(total - 100) > 2:
        problems.append(f"p{pg.pno} upskilling sums to {total}")
    return out


PROD_BOX = Box(140, 735, 562, 780)


def productivity(pg, problems):
    cats = legend(pg, Box(30, 783, 580, 805))
    out = {}
    rows = sorted({round(r["top"], 1) for r in pg.rects(PROD_BOX) if r["height"] > 8})
    if len(rows) != 2:
        problems.append(f"p{pg.pno} productivity: {len(rows)} rows")
        return None
    for key, t in zip(("profile", "global"), rows):
        segs = sorted([r for r in pg.rects(PROD_BOX) if abs(r["top"] - t) < 0.2 and r["height"] > 8], key=lambda r: r["x0"])
        x0, x1 = segs[0]["x0"], segs[-1]["x1"]
        if any(abs(a["x1"] - b["x0"]) > 0.2 for a, b in zip(segs, segs[1:])):
            problems.append(f"p{pg.pno} productivity: gap in {key} row")
        row = []
        for s in segs:
            lab = match_colour(colour(s["non_stroking_color"]), cats)
            if lab is None:
                problems.append(f"p{pg.pno} productivity: unknown colour {colour(s['non_stroking_color'])}")
            row.append({"label": lab, "share": measured((s["x1"] - s["x0"]) / (x1 - x0) * 100)})
        out[key] = row
    return out


def page2(pno, name, problems):
    pg = page(pno)
    skill_cats = legend(pg, Box(140, 202, 580, 214))
    wcats = legend(pg, Box(30, 689, 300, 699))
    aicats = legend(pg, Box(300, 689, 580, 709))
    if len(skill_cats) != 5 or len(wcats) != 3 or len(aicats) != 4:
        problems.append(f"p{pno} legends: {skill_cats} {wcats} {aicats}")
    return {
        "disruption": headline(pg, Box(30, 94, 140, 122), DISRUPT_RE, problems, "disruption"),
        "core_skills": bar_rows(pg, Box(140, 125, 350, 200), skill_cats, problems, "core skills"),
        "rising_skills": bar_rows(pg, Box(352, 125, 565, 200), skill_cats, problems, "rising skills"),
        "upskilling": upskilling(pg, name, problems),
        "workforce_growth": headline(pg, Box(30, 381, 300, 400), WFSIZE_RE, problems, "workforce size"),
        "hc_constraints": headline(pg, Box(300, 381, 580, 400), HC_RE, problems, "human-capital constraints"),
        "talent": bar_rows(pg, Box(34, 500, 296, 575), None, problems, "talent practices"),
        "policy": bar_rows(pg, Box(300, 500, 562, 575), None, problems, "public policy"),
        "workforce_strategies": dot_rows(pg, Box(30, 636, 296, 686), wcats, problems, "workforce strategies"),
        "ai_strategies": dot_rows(pg, Box(300, 636, 562, 686), aicats, problems, "AI strategies"),
        "productivity": productivity(pg, problems),
    }


# ---------------------------------------------------------------- profiles


def head(pno):
    return (page(pno).p.within_bbox((0, 0, 595, 70)).extract_text(x_tolerance=1.5) or "").split("\n") + ["", ""]


def profile_starts():
    out = []
    for pno in range(FIRST, LAST + 1):
        lines = head(pno)
        if len(lines) > 1 and lines[1].strip() == "1 / 2":
            m = HEADER_RE.match(lines[0].strip())
            if not m:
                raise ValueError(f"p{pno}: unreadable header {lines[0]!r}")
            nxt = head(pno + 1)
            if nxt[0].strip() != lines[0].strip() or nxt[1].strip() != "2 / 2":
                raise ValueError(f"p{pno + 1}: second page header {nxt[:2]}")
            out.append((pno, m.group(1).strip(), TYPES[m.group(2)]))
    return out


# Chart titles and subtitles, verbatim. They repeat on every profile with only the profile's name changed,
# so they are stored once as a template ({name}) after checking every profile against it.
TEXT_BOXES = {
    1: {
        "notable_title": Box(30, 66, 200, 77),
        "trends_title": Box(30, 138, 580, 150),
        "trends_sub": Box(30, 164, 580, 196),
        "jobs_title": Box(30, 534, 200, 545),
        "churn_title": Box(30, 550, 135, 561),
        "roles_title": Box(140, 550, 340, 561),
        "roles_sub": Box(140, 562, 345, 590),
    },
    2: {
        "skills_title": Box(30, 66, 200, 77),
        "disruption_title": Box(30, 82, 140, 92),
        "core_title": Box(140, 82, 350, 92),
        "core_sub": Box(140, 94, 350, 102),
        "rising_title": Box(352, 82, 580, 92),
        "rising_sub": Box(352, 94, 580, 102),
        "upskilling_title": Box(30, 225, 580, 236),
        "strategy_title": Box(30, 354, 300, 365),
        "wfsize_title": Box(30, 369, 300, 379),
        "hc_title": Box(300, 369, 580, 379),
        "talent_title": Box(30, 454, 300, 465),
        "talent_sub": Box(30, 466, 300, 485),
        "policy_title": Box(300, 454, 580, 465),
        "policy_sub": Box(300, 466, 580, 485),
        "wstrat_title": Box(30, 597, 300, 608),
        "wstrat_sub": Box(30, 609, 300, 629),
        "aistrat_title": Box(300, 597, 580, 608),
        "aistrat_sub": Box(300, 609, 580, 629),
        "productivity_title": Box(30, 710, 580, 721),
        "productivity_sub": Box(30, 722, 580, 733),
    },
}


NAMED = {"trends_sub", "wstrat_sub", "aistrat_sub"}


def section_text(pno, name):
    out = {}
    for side, boxes in TEXT_BOXES.items():
        pg = page(pno + side - 1)
        for key, box in boxes.items():
            words = [w for w in pg.words(box) if w["size"] > 6]  # leave out 5pt axis and legend text
            t = text_in(pg, Box(min(w["x0"] for w in words) - 0.5, min(w["top"] for w in words) - 0.5,
                                max(w["x1"] for w in words) + 0.5, max(w["bottom"] for w in words) + 0.5)) if words else ""
            # only these subtitles name the profile ("... by 2032 in Argentina.", "Argentina vs. global")
            out[key] = t.replace(f" in {name}.", " in {name}.").replace(f", {name} vs.", ", {name} vs.") if key in NAMED else t
    return out


def profile(pno, name, kind, problems):
    pg = page(pno)
    big = words_text(pg.words(size=15))
    if big != name:
        problems.append(f"p{pno}: title {big!r} vs header {name!r}")
    legend_name = next(k for k, v in TYPES.items() if v == kind)
    p = {"id": f"{kind}:{slug(name)}", "type": kind, "name": name, "pages": [pno, pno + 1], "share_label": f"{legend_name} share"}
    p.update(page1(pno, problems))
    p.update(page2(pno + 1, name, problems))
    p["_text"] = section_text(pno, name)
    return p


def cross_checks(profiles, problems):
    """Global benchmarks are printed or drawn on every profile: they must agree everywhere."""
    seen = defaultdict(set)
    for p in profiles:
        for sec in ("trends", "core_skills", "rising_skills", "talent", "policy", "workforce_strategies", "ai_strategies", "upskilling"):
            for r in p[sec]:
                seen[(sec, r["label"], "global")].add(r["global"]["v"])
                if "global_net" in r:
                    seen[(sec, r["label"], "global_net")].add(r["global_net"]["v"])
        for r in p["roles"]:
            if r["global_net"]:
                seen[("roles", r["label"], "global_net")].add(r["global_net"]["v"])
        if p["productivity"]:
            for r in p["productivity"]["global"]:
                seen[("productivity", r["label"], "global")].add(r["share"]["v"])
        for key in ("churn", "disruption", "workforce_growth", "hc_constraints"):
            if p[key]:
                seen[(key, "", "global")].add(p[key]["global"]["v"])
    for key, vals in seen.items():
        if max(vals) - min(vals) > 0.35:
            problems.append(f"global value differs across profiles: {key} {sorted(vals)}")
    labels = defaultdict(set)
    for p in profiles:
        for sec in ("trends", "roles", "core_skills", "rising_skills", "talent", "policy", "workforce_strategies", "ai_strategies"):
            for r in p[sec]:
                labels[sec].add(r["label"])
    return {k: len(v) for k, v in labels.items()}


# section -> label table; benchmark fields move from rows to the label table (checked identical above)
DIMS = {
    "trends": ("trends", ("global", "global_net")),
    "roles": ("roles", ("global_net",)),
    "core_skills": ("skills", ("global",)),
    "rising_skills": ("skills", ("global",)),
    "upskilling": ("upskilling", ("global",)),
    "talent": ("talent", ("global",)),
    "policy": ("policy", ("global",)),
    "workforce_strategies": ("workforce_strategies", ("global",)),
    "ai_strategies": ("ai_strategies", ("global",)),
}
# a benchmark keeps its own name in the label table where one table serves two charts
DIM_FIELD = {("core_skills", "global"): "core_global", ("rising_skills", "global"): "rising_global"}
VALIDATION_ONLY = ("net_marker", "global_marker")


def compact(profiles):
    """One label table per kind of row; rows refer to it by index (k).

    The global benchmark of a row is printed or drawn identically on every profile (cross_checks), so it is
    stored once with its label, taken from the first profile that shows it.
    """
    dims = defaultdict(list)
    index = {}
    for p in profiles:
        for sec, (dim, fields) in DIMS.items():
            for r in p[sec]:
                key = (dim, r["label"])
                if key not in index:
                    index[key] = len(dims[dim])
                    dims[dim].append({"label": r["label"], "first_page": p["pages"][0 if sec in ("trends", "roles") else 1]})
                d = dims[dim][index[key]]
                for f in fields:
                    name = DIM_FIELD.get((sec, f), f)
                    if name not in d:
                        d[name] = r.get(f)
                if "category" in r:
                    d.setdefault("category", r["category"])
                    assert d["category"] == r["category"], (key, d["category"], r["category"])
                r["k"] = index[key]
                for f in ("label", "category", *fields, *VALIDATION_ONLY):
                    r.pop(f, None)
        prod = p.pop("productivity")
        if "productivity" not in dims:
            dims["productivity"] = [{"label": r["label"]} for r in prod["global"]]
            glob_prod = [{"k": i, "share": r["share"]} for i, r in enumerate(prod["global"])]
        labels = [d["label"] for d in dims["productivity"]]
        p["productivity"] = [{"k": labels.index(r["label"]), "share": r["share"]} for r in prod["profile"]]
        for key in ("churn", "disruption", "workforce_growth", "hc_constraints"):
            p[key].pop("global")
    return dims, glob_prod


def build():
    """Read all 109 profiles; returns (data, problems)."""
    problems = []
    profiles = [profile(pno, name, kind, problems) for pno, name, kind in profile_starts()]
    counts = cross_checks(profiles, problems)
    headline_global = {key: profiles[0][key]["global"] for key in ("churn", "disruption", "workforce_growth", "hc_constraints")}
    template = profiles[0]["_text"]
    for p in profiles:
        t = p.pop("_text")
        for k, v in t.items():
            if v != template[k]:
                problems.append(f"p{p['pages'][0]} {k}: {v!r} differs from the template {template[k]!r}")
    dims, glob_prod = compact(profiles)
    data = {
        "source": SOURCE,
        "pages": [FIRST, LAST],
        "global": {**headline_global, "productivity": glob_prod},
        "text": template,
        "dims": dims,
        "profiles": profiles,
        "counts": counts,
    }
    return data, problems


def main(argv):
    if argv:
        for a in argv:
            problems = []
            m = HEADER_RE.match(head(int(a))[0].strip())
            name, kind = m.group(1).strip(), TYPES[m.group(2)]
            print(json.dumps(profile(int(a), name, kind, problems), ensure_ascii=False))
            print("\n".join(problems) or "no problems", file=sys.stderr)
        return
    data, problems = build()
    print(f"{len(data['profiles'])} profiles; labels: {data['counts']}")
    if problems:
        print(f"{len(problems)} problems")
        print("\n".join(problems[:80]))
        sys.exit(1)
    (OUT_DIR / "profiles.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"wrote profiles.json ({(OUT_DIR / 'profiles.json').stat().st_size // 1024} KB, unlinked: run build.py to link)")


if __name__ == "__main__":
    main(sys.argv[1:])
