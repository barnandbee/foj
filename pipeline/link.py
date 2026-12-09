"""Link figure rows and columns to canonical entities and build the entity list.

Entity types: job, skill, trend, industry, region, family (trend family), category (skill category),
cluster (industry cluster, Table A1).

Matching is exact on normalised WEF wording. Where WEF prints the same role, skill or trend with
different wording in different figures, the variant is listed below with the figure it comes from.
These are identity links between WEF's own labels, not search synonyms.
"""
from __future__ import annotations

import re

from entities import (
    FAMILIES,
    REGIONS,
    SKILL_CATEGORIES,
    footnote_aliases,
    industry_entities,
    match_industry,
    match_region,
    norm_job,
    region_entities,
    skill_entities,
    trend_entities,
)
from pdfgeom import slug

# WEF's shorter wordings of Figure 2.2 job labels (figure where the variant appears -> Figure 2.2 label)
JOB_VARIANTS = {
    "Material-recording and stock clerks": "Material-recording and stock-keeping clerks",  # Figure 4.7
    "Title examiners and searchers": "Title examiners, abstractors, and searchers",  # Figure 4.7
    "Door-to-door sales and street vendors": "Street and door-to-door sales workers***",  # Figure 4.7
}

# Figures whose rows are job roles (Figure 4.7: only rows in the per-role blocks)
JOB_FIGS = ["fig-2-1", "fig-2-2", "fig-2-3", "fig-4-2", "fig-4-5", "fig-4-7", "fig-4-9", "fig-5-12"]

FAMILY_ID = {name: "family:" + key for key, name in FAMILIES.items()}
CATEGORY_ID = {name: "category:" + key for key, name in SKILL_CATEGORIES.items()}


def _job_master(figs):
    f22 = figs["fig-2-2"]
    labels = [r["label"] for r in f22["rows"]]
    aliases = footnote_aliases(f22.get("note", ""), labels)
    jobs = {}
    for lab in labels:
        name = lab.rstrip("*").strip()
        jobs[lab] = {"id": "job:" + slug(name), "type": "job", "name": name}
        if lab in aliases:
            jobs[lab]["full_name"] = aliases[lab]
    index = {}
    for lab, j in jobs.items():
        index[norm_job(lab)] = j
        if j.get("full_name"):
            index[norm_job(j["full_name"])] = j
    for variant, lab in JOB_VARIANTS.items():
        index[norm_job(variant)] = jobs[lab]
    return jobs, index


def link(figs_list):
    """Annotate figures in place; return the entity list."""
    figs = {f["id"]: f for f in figs_list}
    jobs, jindex = _job_master(figs)
    extra_jobs = {}

    for fid in JOB_FIGS:
        f = figs[fid]
        local = footnote_aliases(f.get("note", ""), [r["label"] for r in f["rows"]])
        for r in f["rows"]:
            if fid == "fig-4-7" and r.get("block", "").startswith("A."):
                continue
            lab = r["label"]
            key = norm_job(local.get(lab, lab))
            j = jindex.get(key) or jindex.get(norm_job(lab))
            if j is None:
                # a role WEF names only in this figure: kept as its own entity under its printed name
                name = lab.rstrip("*").strip()
                j = extra_jobs.setdefault(norm_job(name), {"id": "job:" + slug(name), "type": "job", "name": name, "only_in": fid})
            r["entity"] = j["id"]

    # trend families (Figure 2.5 rows), skill categories and family combinations
    for f in figs_list:
        for r in f.get("rows", []):
            if f["id"] == "fig-2-5" and r["label"] in FAMILY_ID:
                r["entity"] = FAMILY_ID[r["label"]]
            if r.get("families"):
                r["entities"] = [FAMILY_ID[x] for x in r["families"]]
            if r.get("categories") and all(c in CATEGORY_ID for c in r["categories"]):
                r["entities"] = [CATEGORY_ID[c] for c in r["categories"]]

    # LinkedIn industries (Box 4.1): exact name matches only, flagged as a different taxonomy
    f = figs.get("fig-b4-1")
    if f:
        for r in f["rows"]:
            e = match_industry(r["label"])
            if e:
                r["entity"] = e
                r["entity_taxonomy"] = "LinkedIn"

    # industry clusters from Table A1
    clusters = {}
    for r in figs["tab-a1"]["rows"]:
        cid = "cluster:" + slug(r["cluster"])
        clusters.setdefault(cid, {"id": cid, "type": "cluster", "name": r["cluster"], "members": []})["members"].append(r["entity"])
        r["cluster_entity"] = cid

    ents = {}
    for e in trend_entities():
        ents[e["id"]] = {**e, "type": "trend", "family_id": "family:" + e["family_key"]}
    for e in skill_entities():
        ents[e["id"]] = {**e, "type": "skill", "category_id": "category:" + e["category_key"]}
    ind_cluster = {m: c["id"] for c in clusters.values() for m in c["members"]}
    for e in industry_entities():
        ents[e["id"]] = {**e, "cluster_id": ind_cluster.get(e["id"])}
    for e in region_entities():
        ents[e["id"]] = e
    for key, name in FAMILIES.items():
        ents["family:" + key] = {"id": "family:" + key, "type": "family", "name": name}
    for key, name in SKILL_CATEGORIES.items():
        ents["category:" + key] = {"id": "category:" + key, "type": "category", "name": name}
    for c in clusters.values():
        ents[c["id"]] = c
    for j in list(jobs.values()) + list(extra_jobs.values()):
        ents[j["id"]] = j

    # references from figures: where each entity appears, with the label as printed
    for e in ents.values():
        e["refs"] = []
        e["labels"] = set()

    def add(eid, ref, label):
        if eid not in ents:
            raise KeyError(f"{ref['fig']}: unknown entity {eid}")
        ents[eid]["refs"].append(ref)
        if label:
            ents[eid]["labels"].add(label.rstrip("*").strip())

    for f in figs_list:
        for i, r in enumerate(f.get("rows", [])):
            if r.get("entity"):
                ref = {"fig": f["id"], "row": i}
                if r.get("entity_taxonomy"):
                    ref["taxonomy"] = r["entity_taxonomy"]
                add(r["entity"], ref, r["label"])
            for eid in r.get("entities", []):
                add(eid, {"fig": f["id"], "row": i, "combination": True}, None)
            if r.get("cluster_entity"):
                add(r["cluster_entity"], {"fig": f["id"], "row": i}, r["cluster"])
        for c in f.get("columns") or []:
            if isinstance(c, dict) and c.get("entity"):
                add(c["entity"], {"fig": f["id"], "col": c["key"]}, c.get("label"))
    for e in ents.values():
        e["labels"] = sorted(lab for lab in e["labels"] if lab != e["name"] and lab.lower() != e["name"].lower())
    return list(ents.values())


# ---------------------------------------------------------------- mentions in the report text


def _names(e):
    names = {e["name"]}
    if e.get("full_name"):
        names.add(e["full_name"])
    if e["type"] == "trend" and e.get("short_src") == "wef":
        names.add(e["short"])
    names.update(e.get("labels", []))
    return {n for n in names if len(n) >= 4}


def mentions(ents, passages):
    """Passages whose text contains one of the entity's WEF names (case-insensitive, whole words)."""
    texts = [(p["id"], p["text"].lower()) for p in passages if p["kind"] != "endnote"]
    for e in ents:
        if e["type"] == "cluster":
            # cluster names ('Talent', 'Consumers', 'Transport') are ordinary words in the text
            e["mentions"] = []
            continue
        pats = [re.compile(r"(?<![a-z0-9])" + re.escape(n.lower()) + r"(?![a-z0-9])") for n in _names(e)]
        e["mentions"] = [pid for pid, t in texts if any(p.search(t) for p in pats)]
    return ents


# ---------------------------------------------------------------- Part II profiles

# WEF's Part II wording of a Figure 5.6 practice (profile label -> Figure 5.6 label)
PRACTICE_VARIANTS = {
    "Removing degree requirements and conduct skills-based hiring": "Removing degree requirements and conducting skills-based hiring",
}
# Part II rows that are also bars in a Part I figure (same survey question, global level)
DIM_FIGS = {"talent": "fig-5-6", "policy": "fig-5-9", "workforce_strategies": "fig-5-3", "ai_strategies": "fig-5-13"}


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def link_profiles(ents_list, data, figs_list):
    """Link profile label tables to entities and Part I figure rows; add economy entities.

    Returns the extended entity list. Roles named only in a profile become job entities of their own.
    """
    from entities import match_skill, match_trend

    ents = {e["id"]: e for e in ents_list}
    figs = {f["id"]: f for f in figs_list}
    dims = data["dims"]
    for d in dims["trends"]:
        d["entity"] = match_trend(d["label"])
    for d in dims["skills"]:
        d["entity"] = match_skill(d["label"])
    jidx = {}
    for e in ents.values():
        if e["type"] == "job":
            for n in [e["name"], e.get("full_name"), *e.get("labels", [])]:
                if n:
                    jidx[norm_job(n)] = e["id"]
    for d in dims["roles"]:
        eid = jidx.get(norm_job(d["label"]))
        if eid is None:
            eid = "job:" + slug(d["label"])
            ents[eid] = {"id": eid, "type": "job", "name": d["label"], "only_in": "part2", "refs": [], "labels": []}
            jidx[norm_job(d["label"])] = eid
        d["entity"] = eid
    for dim, fid in DIM_FIGS.items():
        rows = {_norm(r["label"]): i for i, r in enumerate(figs[fid]["rows"])}
        for d in dims[dim]:
            i = rows.get(_norm(PRACTICE_VARIANTS.get(d["label"], d["label"])))
            if i is None:
                raise KeyError(f"{dim}: no {fid} row for {d['label']!r}")
            d["fig"], d["row"] = fid, i
    for p in data["profiles"]:
        if p["type"] == "economy":
            ents[p["id"]] = {"id": p["id"], "type": "economy", "name": p["name"], "refs": [], "labels": []}
        if p["id"] not in ents:
            raise KeyError(f"profile {p['name']} ({p['pages'][0]}): no entity {p['id']}")
        ents[p["id"]]["profile"] = p["pages"]
    # how many profiles list each linked entity (shown on entity pages and used in search)
    sec_dim = {"trends": "trends", "roles": "roles", "core_skills": "skills", "rising_skills": "skills"}
    for p in data["profiles"]:
        for sec, dim in sec_dim.items():
            for r in p[sec]:
                e = ents[dims[dim][r["k"]]["entity"]]
                e.setdefault("in_profiles", {}).setdefault(sec, 0)
                e["in_profiles"][sec] += 1
    return list(ents.values())
