"""Column-aware report text for full-text search.

Produces passages in reading order, each tagged with page, part, chapter and section:
    {"id": "p82-3", "page": 82, "kind": "body"|"heading"|"box"|"endnote", "level": 1|2|3 (headings),
     "chapter": "5", "section": "5.2", "text": "..."}

Text is verbatim from the PDF. Chart text (inside figure backgrounds), figure headers, sources and
notes are left out: figures are indexed separately from their own JSON.

    python3 report_text.py            # writes site/public/data/report/passages.json and toc.json
    python3 report_text.py 82 88      # print the passages of the given pages
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from pdfgeom import Box, colour, near, page, text_of

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "public" / "data" / "report"

FIRST, LAST = 5, 117  # Preface .. end of the Part II user guide
GUTTER = (346.0, 356.0)  # gap between the two text columns
FIG_GREY = (0.937, 0.937, 0.937)
BOX_BLUE = (0.918, 0.948, 1.0)
RUNNING = {"December 2026 Future of Jobs Report 2027", "December 2026", "Future of Jobs Report 2027"}
# Table A1 runs over two pages as plain text with no figure background
EXCLUDE = {108: [Box(0, 565, 595, 800)], 109: [Box(0, 25, 595, 470)]}


# ---------------------------------------------------------------- table of contents


def toc():
    """Contents (pp.3-4), verbatim: [{num, title, page, level}] with level 0 = part, 1 = chapter, 2 = section."""
    entries, carry = [], ""
    for pno in (3, 4):
        lines = (page(pno).p.extract_text(x_tolerance=1.5) or "").split("\n")
        for ln in lines:
            ln = ln.strip()
            if ln in ("Contents", "December 2026 Future of Jobs Report 2027") or ln.isdigit() and not carry:
                continue
            if ln.startswith("Disclaimer"):
                break
            m = re.fullmatch(r"(.+?)\s+(\d+)", carry + ln)
            if not m:
                carry = carry + ln + " "
                continue
            carry = ""
            text, pg = m.group(1).strip(), int(m.group(2))
            num = None
            mm = re.match(r"(\d+(?:\.\d+)?)\.?\s+(.+)", text)
            if mm:
                num, text = mm.group(1), mm.group(2)
            level = 0 if text.startswith("Part ") else (2 if num and "." in num else 1)
            entries.append({"num": num, "title": text, "page": pg, "level": level})
    return entries


# ---------------------------------------------------------------- page layout


def _regions(pg):
    rects = [r for r in pg.p.rects if r.get("fill") and r["width"] > 300]
    figs = [Box(r["x0"], r["top"], r["x1"], r["bottom"]) for r in rects if near(colour(r.get("non_stroking_color")), FIG_GREY)]
    boxes = [Box(r["x0"], r["top"], r["x1"], r["bottom"]) for r in rects if near(colour(r.get("non_stroking_color")), BOX_BLUE)]
    return figs, boxes


def _figure_header_bands(pg, figs):
    """FIGURE/TABLE labels in the margin, with their title and subtitle to the right: excluded (indexed with the figure)."""
    ws = pg.words()
    bands = []
    for i, w in enumerate(ws):
        t = w["text"]
        is_label = (t in ("FIGURE", "TABLE") and w["x0"] < 135) or (t == "TA" and i + 1 < len(ws) and ws[i + 1]["text"] == "B" and w["x0"] < 135)
        if not is_label:
            continue
        below = [f.top for f in figs if f.top > w["top"] - 2]
        end = min(below) if below and min(below) - w["top"] < 90 else w["top"] + 45
        bands.append(Box(0, w["top"] - 2, 595, end))
    return bands


def _inside(w, boxes):
    return any(b.contains(w) for b in boxes)


def _lines(words):
    """Group words into lines, then split each line at the column gutter (full-width lines are kept whole)."""
    rows = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if rows and abs(rows[-1][0]["top"] - w["top"]) < 1.6:
            rows[-1].append(w)
        else:
            rows.append([w])
    out = []
    for r in rows:
        r.sort(key=lambda w: w["x0"])
        if any(w["x0"] < GUTTER[0] and w["x1"] > GUTTER[1] for w in r):
            out.append({"col": "F", "ws": r})
            continue
        left = [w for w in r if w["x1"] <= GUTTER[1]]
        right = [w for w in r if w["x0"] >= GUTTER[0]]
        if left and right and right[0]["x0"] - left[-1]["x1"] < max(9, 0.4 * max(w["size"] for w in r)):
            out.append({"col": "F", "ws": r})  # an ordinary word space at the gutter: one line across both columns
            continue
        for col, ws in (("L", left), ("R", right)):
            if ws:
                out.append({"col": col, "ws": ws})
    for ln in out:
        ws = ln["ws"]
        ln.update(top=min(w["top"] for w in ws), bottom=max(w["bottom"] for w in ws), x0=ws[0]["x0"],
                  size=max(w["size"] for w in ws), text=text_of(ws))
    return out


def _bands(lines, cuts):
    """Split the page at full-width obstacles; within a band read the left column, then the right."""
    cuts = sorted(set(cuts))
    groups = {}
    for ln in lines:
        k = sum(1 for c in cuts if c <= ln["top"])
        groups.setdefault(k, []).append(ln)
    ordered = []
    for k in sorted(groups):
        g = groups[k]
        full = sorted([l for l in g if l["col"] == "F"], key=lambda l: l["top"])
        if full:
            # full-width lines split the band further
            sub_cuts = [l["top"] for l in full] + [l["bottom"] for l in full]
            parts = {}
            for ln in g:
                if ln["col"] == "F":
                    continue
                kk = sum(1 for c in sub_cuts if c <= ln["top"])
                parts.setdefault(kk, []).append(ln)
            seq = [(l["top"], [l]) for l in full] + [(min(l["top"] for l in v), _lr(v)) for v in parts.values()]
            for _, ls in sorted(seq, key=lambda s: s[0]):
                ordered.extend(ls)
        else:
            ordered.extend(_lr(g))
    return ordered


def _blank_strips(lines, min_gap=16.0):
    """Horizontal strips empty in both columns, with text above and below in both: a new two-column block starts."""
    def gaps(col):
        ls = sorted([l for l in lines if l["col"] == col], key=lambda l: l["top"])
        out, bottom = [], None
        for l in ls:
            if bottom is not None and l["top"] - bottom >= min_gap:
                out.append((bottom, l["top"]))
            bottom = l["bottom"] if bottom is None else max(bottom, l["bottom"])
        return out
    cuts = []
    for a0, a1 in gaps("L"):
        for b0, b1 in gaps("R"):
            lo, hi = max(a0, b0), min(a1, b1)
            if hi - lo >= min_gap:
                cuts.append((lo + hi) / 2)
    return cuts


def _lr(lines):
    return sorted([l for l in lines if l["col"] == "L"], key=lambda l: l["top"]) + sorted([l for l in lines if l["col"] == "R"], key=lambda l: l["top"])


def _kind(ln, boxes):
    if ln["size"] >= 9.8:  # 10pt = box titles, 13pt+ = section headings
        return "heading"
    if _inside(ln["ws"][0], boxes):
        return "box"
    if ln["size"] < 8.5:
        return "endnote"
    return "body"


def _join(lines):
    s = ""
    for ln in lines:
        t = ln["text"]
        if not s:
            s = t
        elif s.endswith("-") and not s.endswith(" -"):
            s += t  # hyphenated compound broken across lines: keep the hyphen
        else:
            s += " " + t
    return _clean(s)


def _clean(s):
    s = re.sub(r"\s+", " ", s).strip()
    # bold or italic runs end in a separate word, which leaves a space before punctuation
    s = re.sub(r"\s+([.,;:!?)\]’”])", r"\1", s)
    return re.sub(r"([(\[‘“])\s+", r"\1", s)


def merge_continuations(passages):
    """Join a paragraph broken across columns or pages: no closing punctuation, next starts in lower case."""
    out = []
    for p in passages:
        if out:
            q = out[-1]
            open_end = not re.search(r"[.!?:;”\"’)]$", q["text"])
            # a long paragraph cut mid-sentence; list items ('– ...') and run-in subheadings are left alone
            mid_sentence = len(q["text"]) > 100 and not q["text"].startswith("–") and not p["text"].startswith("–")
            if (q["kind"] == p["kind"] and q["kind"] in ("body", "box") and open_end
                    and (re.match(r"[a-z0-9(]", p["text"]) or mid_sentence or re.match(r"– [a-z]", p["text"]))):
                q["text"] = q["text"] + " " + p["text"]
                if p["page"] != q["page"]:
                    q["to_page"] = p["page"]
                continue
        out.append(dict(p))
    return out


ENDNOTE_PAGES = range(103, 107)


def endnote_passages(pno):
    """Endnotes are one full-width column with numbers in the margin: '12.' then the note text."""
    pg = page(pno)
    words = [w for w in pg.words() if 15 < w["top"] < 800 and 7.9 <= w["size"] <= 8.6]
    rows = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if rows and abs(rows[-1][0]["top"] - w["top"]) < 1.6:
            rows[-1].append(w)
        else:
            rows.append([w])
    notes, cur = [], None
    for r in rows:
        r.sort(key=lambda w: w["x0"])
        if r[0]["x1"] < 135 and re.fullmatch(r"\d+\.", r[0]["text"]):
            cur = {"num": int(r[0]["text"][:-1]), "lines": [r[1:]]}
            notes.append(cur)
        elif cur is not None:
            cur["lines"].append(r)
    out = []
    for n in notes:
        text = ""
        for ln in n["lines"]:
            t = text_of(ln)
            # URLs broken across lines continue without a space
            text = text + t if text.endswith(("/", ".", "-")) and re.search(r"https?://\S*$", text) else (text + " " + t).strip()
        out.append({"page": pno, "kind": "endnote", "num": n["num"], "text": _clean(text), "size": 8.0})
    head = [w for w in pg.words() if w["size"] > 30]
    if head:
        out.insert(0, {"page": pno, "kind": "heading", "text": text_of(head), "size": head[0]["size"]})
    return out


def page_passages(pno):
    if pno in ENDNOTE_PAGES:
        return endnote_passages(pno)
    pg = page(pno)
    figs, boxes = _regions(pg)
    excl = figs + _figure_header_bands(pg, figs) + EXCLUDE.get(pno, [])
    words = [w for w in pg.words() if 15 < w["top"] < 800 and w["size"] >= 7.9 and not _inside(w, excl)]
    # Box labels are letter-spaced ('B O X 5 . 3'); drop them, the box title that follows is kept
    words = [w for w in words if not (w["x1"] < 135 and w["size"] <= 10.5)]
    lines = _lines(words)
    cuts = [f.top for f in figs] + [f.bottom for f in figs] + [b.top for b in boxes] + [b.bottom for b in boxes]
    cuts += _blank_strips(lines)
    # chapter numbers in the margin, and the running header
    lines = [l for l in lines if not re.fullmatch(r"\d{1,2}", l["text"]) and l["text"] not in RUNNING]
    ordered = _bands(lines, cuts)
    paras, cur = [], []
    for ln in ordered:
        k = _kind(ln, boxes)
        if cur:
            prev = cur[-1]
            pk = _kind(prev, boxes)
            gap = ln["top"] - prev["bottom"]
            same_size = abs(prev["size"] - ln["size"]) < 0.6
            if k == "heading":
                # second line of a numbered heading starts at the text column, right of the margin number
                aligned = abs(prev["x0"] - ln["x0"]) < 6 or (prev["x0"] < 140 and 140 <= ln["x0"] < 150)
                same_flow = pk == k and same_size and 0 <= gap < 0.5 * ln["size"] and aligned
            else:
                same_flow = prev["col"] == ln["col"] and 0 <= gap < 5.5 and pk == k and same_size
            starts_item = k != "heading" and ln["text"][:1] in ("–", "•") and pk != "heading"
            if not same_flow or starts_item:
                paras.append(cur)
                cur = []
        cur.append(ln)
    if cur:
        paras.append(cur)
    out = []
    for p in paras:
        k = _kind(p[0], boxes)
        rec = {"page": pno, "kind": k, "text": _join(p), "size": p[0]["size"]}
        if k == "endnote" and pno < 103:
            rec["kind"] = "body"  # 8pt text before the endnotes section (e.g. key findings sub-points)
        out.append(rec)
    return [o for o in out if o["text"] and not re.fullmatch(r"\d{1,3}", o["text"])]


# ---------------------------------------------------------------- chapter / section tagging


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def tag(passages, entries):
    """Walk passages in order; switch chapter/section when a heading matches the next contents entry."""
    chapter, section = None, None
    flat = [e for e in entries if e["page"] <= LAST]
    pending = list(flat)
    for p in passages:
        if p["kind"] == "heading":
            hn = _norm(p["text"])
            for i, e in enumerate(pending[:4]):
                en = _norm(e["title"])
                num = (e["num"] or "").replace(".", " ")
                if hn in (en, _norm((e["num"] or "") + " " + e["title"])) or (num and hn == (num + " " + en).strip()) or (
                        len(en) > 12 and hn.endswith(en)):
                    if e["level"] == 1 or e["level"] == 0:
                        chapter = e["num"] or e["title"]
                        section = None
                    else:
                        section = e["num"]
                    p["level"] = e["level"] if e["level"] else 1
                    pending = pending[i + 1:]
                    break
            else:
                p["level"] = 3
        # pages before a heading is found fall back on the contents page numbers
        if chapter is None or (pending and p["page"] >= pending[0]["page"] + 1):
            past = [e for e in flat if e["page"] <= p["page"]]
            if past:
                last_ch = [e for e in past if e["level"] in (0, 1)][-1]
                chapter = last_ch["num"] or last_ch["title"]
                secs = [e for e in past if e["level"] == 2 and e["page"] >= last_ch["page"]]
                section = secs[-1]["num"] if secs else None
                pending = [e for e in flat if e["page"] > p["page"]]
        p["chapter"] = chapter
        p["section"] = section
    return passages


def build():
    entries = toc()
    passages = []
    for pno in range(FIRST, LAST + 1):
        passages.extend(page_passages(pno))
    passages = merge_continuations(passages)
    tag(passages, entries)
    counts = {}
    for p in passages:
        n = counts.get(p["page"], 0) + 1
        counts[p["page"]] = n
        p["id"] = f"p{p['page']}-{n}"
        p.pop("size", None)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "passages.json").write_text(json.dumps(passages, ensure_ascii=False, separators=(",", ":")))
    (OUT / "toc.json").write_text(json.dumps(entries, ensure_ascii=False, indent=1))
    words = sum(len(p["text"].split()) for p in passages)
    print(f"wrote {len(passages)} passages ({words} words) from pp.{FIRST}-{LAST}; {len(entries)} contents entries")
    return passages


if __name__ == "__main__":
    if len(sys.argv) > 1:
        entries = toc()
        ps = []
        for a in sys.argv[1:]:
            ps.extend(page_passages(int(a)))
        for p in merge_continuations(ps):
            print(f"[{p['page']} {p['kind']} {p['size']}] {p['text'][:300]}")
    else:
        build()
