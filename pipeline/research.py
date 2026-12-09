"""Build site/public/data/research.json for the Research tab.

    python3 research.py

Combines the theory library (research/theories.json, from research_import.py), the reading list
(research_papers.py) and the editorial links (research_links.py). Stops if any link names a
theory, paper, report passage, figure or entity that does not exist. Needs the report data in
site/public/data (written by build.py), but not the PDF.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import research_links as L
import research_papers as RP

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "public" / "data"
THEORIES = Path(__file__).parent / "research" / "theories.json"

SOURCE = {
    "theories": "Theory summaries and notes were collated by the site owner from the sources listed for each theory, starting from the MARCR ‘Career Theories and Theorists’ page.",
    "theories_url": "https://marcr.net/marcr-for-career-professionals/career-theory/career-theories-and-theorists/",
    "papers": "Reading list from the site owner’s library of career guidance, future-of-work and education research.",
}


# Keys whose values are ids or addresses, left as they are by curly().
IDS = {"id", "url", "theories_url", "theory", "skill", "coll", "passages", "figures", "entities", "confidence", "source"}


def curly(x, key=""):
    """Typographic quotes and apostrophes in display text, as elsewhere on the site."""
    if key in IDS:
        return x
    if isinstance(x, dict):
        return {k: curly(v, k) for k, v in x.items()}
    if isinstance(x, list):
        return [curly(v, key) for v in x]
    if not isinstance(x, str):
        return x
    x = re.sub(r"(?<=\w)'(?=\w)", "’", x)
    x = re.sub(r"(?<=[\w.,;:!?)])'", "’", x)
    x = re.sub(r"'(?=\d\d\b)", "’", x)  # elided years, as in CHI '21
    x = x.replace("'", "‘")
    x = re.sub(r'(?<=[\w.,;:!?)])"', "”", x)
    return x.replace('"', "“")


def build() -> tuple[dict, list[str]]:
    lib = json.loads(THEORIES.read_text())
    theories = {t["id"]: t for t in lib["theories"]}
    papers = {p["id"]: p for p in RP.PAPERS}
    passages = {p["id"] for p in json.loads((DATA / "report" / "passages.json").read_text())}
    figures = {f["id"] for f in json.loads((DATA / "figures" / "index.json").read_text())}
    entities = {e["id"] for e in json.loads((DATA / "entities.json").read_text())}
    problems = []

    def check(kind, ids, known, where):
        for i in ids:
            if i not in known:
                problems.append(f"{where}: unknown {kind} {i!r}")

    if len(papers) != len(RP.PAPERS):
        problems.append("duplicate paper ids")
    for p in RP.PAPERS:
        if p["coll"] not in RP.COLLECTIONS:
            problems.append(f"paper {p['id']}: unknown collection {p['coll']!r}")
    themes = []
    seen = set()
    for t in L.THEMES:
        where = f"theme {t['id']}"
        if t["id"] in seen:
            problems.append(f"{where}: duplicate theme id")
        seen.add(t["id"])
        r = t["report"]
        check("passage", r["passages"], passages, where)
        check("figure", r["figures"], figures, where)
        check("entity", r["entities"], entities, where)
        check("theory", [x[0] for x in t["theories"]], theories, where)
        check("paper", [x[0] for x in t["papers"]], papers, where)
        for kind in ("theories", "papers"):
            ids = [x[0] for x in t[kind]]
            if len(ids) != len(set(ids)):
                problems.append(f"{where}: repeated {kind}")
        themes.append({
            "id": t["id"], "title": t["title"], "intro": t["intro"], "report": r,
            "theories": [{"id": i, "why": w} for i, w in t["theories"]],
            "papers": [{"id": i, "why": w} for i, w in t["papers"]],
        })
    skills = []
    for s in L.SKILLS:
        check("entity", [s["skill"]], entities, "skills")
        check("theory", [x[0] for x in s["links"]], theories, f"skills {s['skill']}")
        skills.append({"skill": s["skill"], "links": [{"theory": t, "concept": c, "why": w} for t, c, w in s["links"]]})
    for g in L.GAPS:
        check("passage", g["passages"], passages, f"gap {g['title']}")
        check("entity", g["entities"], entities, f"gap {g['title']}")
    data = {
        "source": SOURCE, "families": lib["families"], "collections": RP.COLLECTIONS,
        "theories": lib["theories"], "papers": RP.PAPERS, "themes": themes, "skills": skills, "gaps": L.GAPS,
    }
    return curly(data), problems


def main() -> None:
    data, problems = build()
    if problems:
        print("\n".join(problems), file=sys.stderr)
        raise SystemExit(f"research.json not written: {len(problems)} problem(s)")
    (DATA / "research.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    linked_t = {x["id"] for t in data["themes"] for x in t["theories"]} | {l["theory"] for s in data["skills"] for l in s["links"]}
    linked_p = {x["id"] for t in data["themes"] for x in t["papers"]}
    print(f"wrote research.json: {len(data['themes'])} themes, {len(data['theories'])} theories ({len(linked_t)} linked), "
          f"{len(data['papers'])} papers ({len(linked_p)} linked)")


if __name__ == "__main__":
    main()
