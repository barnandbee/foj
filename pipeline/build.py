"""Run every Part I extractor and the Part II profile reader, and write the JSON the site reads.

    python3 build.py            # write site/public/data/figures/*.json
    python3 build.py --qa       # also print titles, sources and value counts for review
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

import link
import research
import part1_ch12
import part1_ch3
import part1_ch4
import part1_ch5
import part2
import report_text

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "public" / "data" / "figures"
MODULES = [part1_ch12, part1_ch3, part1_ch4, part1_ch5]
SOURCES = {"printed", "measured", "colour"}


def clean(o):
    """Drop private keys (leading underscore) used during extraction."""
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items() if not k.startswith("_")}
    if isinstance(o, list):
        return [clean(v) for v in o]
    if isinstance(o, tuple):
        return [clean(v) for v in o]
    return o


def value_records(o, path=""):
    """Yield (path, record) for every value record {v, src} in a figure."""
    if isinstance(o, dict):
        if "v" in o and "src" in o:
            yield path, o
            return
        for k, v in o.items():
            yield from value_records(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from value_records(v, f"{path}[{i}]")


def check(fig):
    problems = []
    for key in ("id", "ref", "page", "title", "chapter"):
        if not fig.get(key) and fig.get(key) != 0:
            problems.append(f"missing {key}")
    for path, rec in value_records(fig):
        if rec["src"] not in SOURCES:
            problems.append(f"{path}: bad src {rec['src']}")
        if not isinstance(rec["v"], (int, float)):
            problems.append(f"{path}: non-numeric v {rec['v']!r}")
    return problems


def chapter_order(fig):
    import re

    ch = fig.get("chapter")
    num = [int(n) for n in re.findall(r"\d+", fig["ref"])]
    return (99 if ch == "annex" else int(ch) if str(ch).isdigit() else 0, fig["page"], num)


def main(qa=False):
    OUT.mkdir(parents=True, exist_ok=True)
    figs, failures = [], []
    for mod in MODULES:
        for fn in mod.FIGURES:
            t0 = time.time()
            try:
                fig = clean(fn())
            except Exception as e:  # report every failure, then stop
                failures.append(f"{mod.__name__}.{fn.__name__}: {type(e).__name__}: {e}")
                continue
            fig["_secs"] = round(time.time() - t0, 2)
            figs.append(fig)
    if failures:
        print("\n".join(failures))
        sys.exit(1)
    ids = Counter(f["id"] for f in figs)
    dup = [i for i, n in ids.items() if n > 1]
    assert not dup, f"duplicate figure ids: {dup}"
    problems = {f["id"]: check(f) for f in figs}
    problems = {k: v for k, v in problems.items() if v}
    if problems:
        for k, v in problems.items():
            print(k, v[:5])
        sys.exit(1)
    figs.sort(key=chapter_order)
    entities = link.link(figs)
    t0 = time.time()
    profiles, p2_problems = part2.build()
    if p2_problems:
        print("\n".join(p2_problems[:80]))
        sys.exit(1)
    entities = link.link_profiles(entities, profiles, figs)
    profiles.pop("counts")
    (OUT.parent / "profiles.json").write_text(json.dumps(profiles, ensure_ascii=False, separators=(",", ":")))
    print(f"wrote {len(profiles['profiles'])} profiles ({time.time() - t0:.0f}s)")
    passages = report_text.build()
    link.mentions(entities, passages)
    (OUT.parent / "entities.json").write_text(json.dumps(entities, ensure_ascii=False, separators=(",", ":")))
    print(f"wrote {len(entities)} entities")
    index = []
    totals = Counter()
    for f in figs:
        secs = f.pop("_secs")
        counts = Counter(rec["src"] for _, rec in value_records(f))
        totals.update(counts)
        (OUT / f"{f['id']}.json").write_text(json.dumps(f, ensure_ascii=False, separators=(",", ":")))
        index.append({
            "id": f["id"], "ref": f["ref"], "page": f["page"], "title": f["title"], "subtitle": f.get("subtitle", ""),
            "chapter": f["chapter"], "section": f.get("section", ""), "kind": f.get("chart", {}).get("kind", ""),
            "partner": f.get("partner"), "box": f.get("box"), "values": dict(counts),
        })
        if qa:
            print(f"{f['ref']:<13} p{f['page']:<4} {secs:>5}s  {dict(counts)}")
            print(f"    title:    {f['title']}")
            print(f"    subtitle: {f.get('subtitle', '')[:200]}")
            print(f"    source:   {f.get('source', '')[:120]}")
            if f.get("note"):
                print(f"    note:     {f['note'][:200]}")
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1))
    # one bundle for the site, so profile pages can draw from every figure without extra requests
    (OUT.parent / "figures.json").write_text(json.dumps(figs, ensure_ascii=False, separators=(",", ":")))
    print(f"wrote {len(figs)} figures to {OUT.relative_to(ROOT)}; values: {dict(totals)}")
    research.main()


if __name__ == "__main__":
    main(qa="--qa" in sys.argv)
