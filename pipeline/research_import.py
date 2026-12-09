"""Import the public part of the career-theory library from the site owner's spreadsheets.

    python3 research_import.py <Career_Theories_MARCR_Summary.xlsx> <Career_Theories_Reference.xlsx>

Writes pipeline/research/theories.json. The spreadsheets themselves are private and are not
committed. Only these fields are taken: theory name, family, category, theorists, summary, key
concepts, strengths, criticisms, key reference and verified links. Never taken: the
'Referenced in your work' and 'Example from your work' columns, assignment codes, the
confidence notes themselves, and any link marked '(verify)'.

The paper reading lists are not imported automatically: their rows need checking one by one
(working notes, duplicates, own drafts), so the public list is kept by hand in
research_papers.py.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import openpyxl

OUT = Path(__file__).parent / "research" / "theories.json"

# MARCR sheet ID -> short id used in links and page addresses.
IDS = {
    1: "parsons", 2: "rodger", 3: "holland", 4: "twa", 5: "schein", 6: "brown-values",
    7: "ginzberg", 8: "super", 9: "gottfredson", 10: "howard", 11: "riverin-simard",
    12: "miller-tiedeman", 13: "roe", 14: "savickas-style", 15: "mbti", 16: "16pf",
    17: "big-five", 18: "bandura", 19: "sltcdm", 20: "ltcc", 21: "happenstance", 22: "scct",
    23: "tiedeman-ohara", 24: "arroba", 25: "cip", 26: "career-inaction", 27: "maslow",
    28: "herzberg", 29: "vroom", 30: "chen-sdt", 31: "roberts", 32: "law-community",
    33: "careership", 34: "pwt", 35: "pope", 36: "arthur-culture", 37: "constructivist",
    38: "career-construction", 39: "narrative", 40: "contextual-action", 41: "stf",
    42: "chaos", 43: "career-writing", 44: "hansen-ilp", 45: "hope-action",
    46: "storyboarding", 47: "solution-focused", 48: "strengths-based", 49: "boundaryless",
    50: "protean", 51: "career-engagement", 52: "bernes", 53: "coherent-practice",
    54: "sparks", 55: "schlossberg", 56: "nicholson-west", 57: "lewin", 58: "scott-jaffe",
    59: "lippitt", 60: "transtheoretical", 61: "rogers", 62: "egan", 63: "cormier-hackney",
    64: "reid-fielding", 65: "first", 66: "motivational-interviewing", 67: "grow",
    68: "woop", 69: "act", 70: "dots", 71: "sesifu", 72: "ntu-continuum", 73: "hambly",
    74: "kolb", 75: "gibbs", 76: "schon", 77: "rolfe",
}

# Theories in the reference workbook that the MARCR list does not cover.
# Row label prefix -> (id, family number, category).
EXTRA = {
    "Binder, Davis & Bloom": ("career-funnelling", 7, "Career theory"),
    "Okay-Somerville & Scholarios": ("graduate-self-management", 9, "Career theory"),
    "Inkson": ("career-metaphors", 8, "Career theory"),
    "Kahneman": ("kahneman", 5, "Decision-making theory"),
    "Vygotsky": ("vygotsky", 13, "Learning & reflection model"),
    "Mezirow": ("mezirow", 13, "Learning & reflection model"),
    "Kegan": ("kegan", 13, "Learning & reflection model"),
    "Bloom et al.": ("bloom-taxonomy", 13, "Learning & reflection model"),
    "Fleming & Mills": ("vark", 13, "Learning & reflection model"),
    "Sweller": ("sweller", 13, "Learning & reflection model"),
    "Tuckman": ("tuckman", 13, "Group and leadership model"),
    "Ertmer & Newby": ("ertmer-newby", 13, "Learning & reflection model"),
    "Praslova": ("kirkpatrick-praslova", 13, "Evaluation model"),
    "Goleman": ("goleman", 13, "Group and leadership model"),
    "Hawkins": ("hawkins", 13, "Group and leadership model"),
    "Fung": ("fung", 13, "Curriculum framework"),
}

FAMILIES = {
    1: "Matching and person-environment fit", 2: "Developmental", 3: "Psychodynamic and personality",
    4: "Learning and social cognitive", 5: "Decision-making", 6: "Motivation and needs",
    7: "Sociological, structural and social justice", 8: "Constructivist, narrative and systems",
    9: "Contemporary and organisational careers", 10: "Transition and change",
    11: "Guidance, counselling and coaching models", 12: "Reflection and experiential learning",
    13: "Learning, teaching and leadership",
}

# Sentences in the reference workbook that describe the owner's own use of a theory, not the theory.
TRIM = [
    " Used repeatedly to justify scaffolded one-to-one and mentoring support in career learning.",
    ", particularly noting the difficulty of catering for Aural and Kinaesthetic styles online",
]

URL = re.compile(r"https?://\S+")
NOT_CONFIRMED = {"not confirmed", "not assessed", "not assessed."}


def text(v) -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip()


def trim(s: str) -> str:
    for t in TRIM:
        s = s.replace(t, "")
    return s


def links(cell: str) -> list[dict]:
    """Verified links only: a URL followed by '(verify)' was written from memory and is dropped."""
    out = []
    for seg in re.split(r"(?<=\.)\s+(?=[A-Z])", cell):
        for m in URL.finditer(seg):
            after = seg[m.end():m.end() + 10]
            if "(verify)" in after:
                continue
            url = m.group(0).rstrip(".,;")
            while url.endswith(")") and url.count(")") > url.count("("):
                url = url[:-1]
            label = text(seg[:m.start()]).rstrip(" .:")
            out.append({"url": url, "label": label})
    return out


def marcr(path: str) -> list[dict]:
    ws = openpyxl.load_workbook(path, data_only=True)["Theories"]
    head = [text(c) for c in next(ws.iter_rows(max_row=1, values_only=True))]
    want = ["ID", "Theory family", "Theory / model", "Category", "Theorist(s) and date (per MARCR)", "Summary",
            "Key concepts", "Strengths", "Criticisms / limitations", "Key reference (Harvard)", "Link / DOI", "Confidence / notes"]
    col = {k: head.index(k) for k in want}
    out = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[col["ID"]] is None:
            continue
        n = int(r[col["ID"]])
        fam = int(text(r[col["Theory family"]]).split(".")[0])
        conf_raw = text(r[col["Confidence / notes"]]).lower()
        conf = "high" if conf_raw.startswith("high") else "medium" if conf_raw.startswith("medium") else "low"
        t = {
            "id": IDS[n], "name": text(r[col["Theory / model"]]), "family": fam, "category": text(r[col["Category"]]),
            "theorists": text(r[col["Theorist(s) and date (per MARCR)"]]), "confidence": conf, "source": "marcr",
        }
        concepts = text(r[col["Key concepts"]])
        if concepts.lower() not in NOT_CONFIRMED:
            t |= {
                "summary": text(r[col["Summary"]]), "concepts": concepts,
                "strengths": text(r[col["Strengths"]]), "criticisms": text(r[col["Criticisms / limitations"]]),
            }
            ref = text(r[col["Key reference (Harvard)"]])
            if "to be confirmed" not in ref:
                t["ref"] = ref
            t["links"] = links(text(r[col["Link / DOI"]]))
        for k in ("summary", "concepts", "strengths", "criticisms"):
            if k in t and re.search(r"\bI (could|have|am|was|did|think|found)\b|\b(my|your|you)\b", t[k]):
                raise SystemExit(f"personal wording in {t['id']}.{k}: {t[k][:80]}")
        out.append(t)
    return out


def extras(path: str) -> list[dict]:
    wb = openpyxl.load_workbook(path, data_only=True)
    out = []
    for name in ("Career Development Theories", "Learning & Teaching Theories"):
        ws = wb[name]
        for r in ws.iter_rows(min_row=6, values_only=True):
            label = text(r[0])
            key = next((k for k in EXTRA if label.startswith(k)), None)
            if not key:
                continue
            tid, fam, cat = EXTRA[key]
            who, _, what = label.partition(" — ")
            who = re.sub(r"\s*\((adapting [^)]*)\)", r", \1", who)
            out.append({
                "id": tid, "name": f"{what} ({who})" if what else label, "family": fam, "category": cat,
                "theorists": who, "confidence": "high", "source": "reference",
                "summary": trim(text(r[2])), "concepts": text(r[1]), "links": [],
            })
    missing = set(v[0] for v in EXTRA.values()) - {t["id"] for t in out}
    if missing:
        raise SystemExit(f"extra theories not found: {sorted(missing)}")
    return out


def main(argv: list[str]) -> None:
    if len(argv) != 2:
        raise SystemExit(__doc__)
    theories = marcr(argv[0]) + extras(argv[1])
    ids = [t["id"] for t in theories]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        raise SystemExit(f"duplicate ids: {dup}")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"families": FAMILIES, "theories": theories}, ensure_ascii=False, indent=1) + "\n")
    print(f"wrote {len(theories)} theories to {OUT}")


if __name__ == "__main__":
    main(sys.argv[1:])
