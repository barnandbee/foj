"""Canonical entities used to link figures together.

Names are WEF's own wording. Where WEF uses different wordings for the same thing in
different figures, `match_*` maps the variant onto the canonical entry; the figure keeps
its own printed label.
"""
from __future__ import annotations

import re

from pdfgeom import slug

FAMILIES = {
    "tech": "Technological transformation",
    "geo": "Geopolitics and geoeconomics",
    "demo": "Demographic change and labour supply",
    "macro": "Macroeconomic and market context",
    "climate": "Climate and energy",
}

# (canonical name as in Figure 1.1, family per Figure 1.1 colour, WEF short label from Figure 5.5 or None)
TRENDS = [
    ("Increasing adoption of and advances in generative and agentic Artificial Intelligence (AI)", "tech", "Gen AI"),
    ("Expanding digital infrastructure, access and connectivity", "tech", "Digital Infrastructure"),
    ("Increasing adoption of and advances in cybersecurity and digital trust technologies", "tech", "Cybersecurity"),
    ("Escalation of geopolitical tensions and armed conflicts", "geo", "Geopolitical Tensions"),
    ("Increasing adoption of and advances in physical automation, robotics and sensing technologies", "tech", "Robotics Automation"),
    ("Ageing and declining working-age populations", "demo", "Ageing Population"),
    ("Higher interest rates and cost of capital", "macro", "Cost Of Capital"),
    ("Low or uneven global economic growth", "macro", "Low Growth"),
    ("Increasing adoption of and advances in cloud, edge and compute infrastructure", "tech", "Cloud Compute"),
    ("Growing working-age and youth populations", "demo", "Growing Population"),
    ("Rising tariffs and import barriers", "geo", "Tariffs"),
    ("Rising climate adaptation, mitigation and energy-market regulation", "climate", "Climate Regulation"),
    ("Increasing adoption of and advances in newer energy and energy technologies (renewable, nuclear, emerging)", "climate", "New Energy"),
    ("Rising market concentration and dominance of large platforms and technology ecosystems", "tech", "Market Concentration"),
    ("Expansion of industrial policy and state intervention in markets", "geo", "Industrial Policy"),
    ("Growth in cross-border trade in services, including remote work and digitally delivered services", "geo", None),
    ("Increasing adoption of and advances in semiconductor and advanced computing technologies", "tech", None),
    ("Increasing migration and labour mobility", "demo", "Increasing Migration"),
    ("Rising export controls and barriers", "geo", "Export Controls"),
    ("Increasing adoption of and advances in other frontier technologies (e.g. quantum, space technologies, new materials, etc.)", "tech", "Frontier Tech"),
    ("Diverging incomes and rising societal polarization", "macro", "Polarization"),
    ("Restrictions on foreign investments and technology flows", "geo", "Investment Restrictions"),
    ("Increasing adoption of and advances in biotechnology and health technologies", "tech", "Biotech Health"),
    ("Increasing adoption of and advances in fossil fuel energy (oil, natural gas, coal)", "climate", "Fossil Energy"),
    ("Decreasing migration and labour mobility", "demo", "Decreasing Migration"),
]

# Short labels for the two trends that have no WEF short label. Site text, not WEF wording.
SITE_SHORT = {
    "Growth in cross-border trade in services, including remote work and digitally delivered services": "Cross-border services trade",
    "Increasing adoption of and advances in semiconductor and advanced computing technologies": "Semiconductors",
}

_STOP = {"of", "and", "in", "the", "to", "a", "increasing", "adoption", "advances", "rising", "e", "g", "etc", "including", "other"}


def _toks(s):
    s = s.lower().replace("artificial intelligence", "ai").replace("fossil-fuel", "fossil fuel")
    return {t for t in re.findall(r"[a-z]+", s) if t not in _STOP}


def trend_id(name):
    for full, fam, short in TRENDS:
        if full == name:
            return "trend:" + slug(short or SITE_SHORT[full])
    raise KeyError(name)


def match_trend(label: str):
    """Map any WEF wording of a trend (long or Figure 5.5 short form) to its id."""
    lab = label.strip()
    for full, fam, short in TRENDS:
        if short and lab.lower() == short.lower():
            return trend_id(full)
    lt = _toks(lab)
    best, score = None, 0.0
    for full, fam, short in TRENDS:
        ft = _toks(full)
        j = len(lt & ft) / max(1, len(lt | ft))
        if len(lt) >= 2:
            j = max(j, 0.9 * len(lt & ft) / len(lt) if lt <= ft else 0)
        if j > score:
            best, score = full, j
    if score < 0.45:
        raise KeyError(f"no trend match for {label!r} (best {best!r} {score:.2f})")
    # disambiguate increasing/decreasing/growing/ageing pairs
    low = lab.lower()
    if "migration" in low:
        best = "Decreasing migration and labour mobility" if "decreas" in low else "Increasing migration and labour mobility"
    return trend_id(best)


def trend_entities():
    out = []
    for i, (full, fam, short) in enumerate(TRENDS):
        out.append(
            {
                "id": trend_id(full),
                "type": "trend",
                "name": full,
                "short": short or SITE_SHORT[full],
                "short_src": "wef" if short else "site",
                "family": FAMILIES[fam],
                "family_key": fam,
            }
        )
    return out


SKILL_CATEGORIES = {
    "tech": "Technology skills",
    "human": "Human-centric skills",
    "business": "Business and management skills",
    "energy": "Energy and resource transition skills",
    "maker": "Maker skills",
}

# Category colours as drawn in Chapter 3 bar charts (Figures 3.3, 3.5, 3.10).
SKILL_COLOURS = {
    "tech": (0.667, 0.204, 0.878),
    "human": (0.149, 0.29, 0.6),
    "business": (0.322, 0.569, 1.0),
    "energy": (0.0, 0.82, 0.49),
    "maker": (1.0, 0.584, 0.0),
}

# The 34 skills of the WEF Global Skills Taxonomy used in the survey, in Figure 3.3 order,
# with the category given by the bar colour in Figure 3.3.
SKILLS = [
    ("AI literacy", "tech"),
    ("AI, automation and data application", "tech"),
    ("Agility, flexibility and resilience", "human"),
    ("Analytical and systems thinking", "human"),
    ("Creative thinking", "human"),
    ("Leadership and social influence", "human"),
    ("Curiosity and lifelong learning", "human"),
    ("Collaboration", "human"),
    ("Technological literacy (excluding AI)", "tech"),
    ("Customer service and service orientation", "business"),
    ("Motivation and self-awareness", "human"),
    ("Active listening and empathy", "human"),
    ("Talent management", "business"),
    ("Business ethics and governance", "business"),
    ("Verbal and written communication", "human"),
    ("Cybersecurity and networks", "tech"),
    ("Attention to detail and dependability", "human"),
    ("Quality and risk management", "business"),
    ("Financial and operations management", "business"),
    ("Economic and financial literacy", "business"),
    ("Mentoring and teaching", "human"),
    ("Sustainable resource management", "energy"),
    ("Mathematical and statistical thinking", "human"),
    ("Multilingualism", "human"),
    ("Design and user experience", "tech"),
    ("Programming", "tech"),
    ("Marketing and media", "business"),
    ("Operating equipment and machinery", "maker"),
    ("Autonomous systems application and design", "tech"),
    ("Energy and environmental systems literacy", "energy"),
    ("Assisting and caring", "human"),
    ("Energy and utilities management", "energy"),
    ("Handling and processing material resources", "maker"),
    ("Constructing and installing", "maker"),
]


def skill_id(name: str) -> str:
    return "skill:" + slug(name)


def norm_skill(s: str) -> str:
    s = s.lower().replace("’", "'").replace("–", "-")
    s = s.replace("empathy and active listening", "active listening and empathy")
    s = s.replace("teaching, mentoring and coaching", "mentoring and teaching")
    s = s.replace("technological literacy (excluding ai)", "technological literacy excluding ai")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


_SKILL_NORM = {norm_skill(n): n for n, _ in SKILLS}


def match_skill(label: str) -> str:
    """Exact match on the normalised skill name; raises if the label is not one of the 34 skills."""
    k = norm_skill(label.rstrip("*").strip())
    if k not in _SKILL_NORM:
        raise KeyError(f"unknown skill label: {label!r}")
    return skill_id(_SKILL_NORM[k])


def skill_entities():
    return [{"id": skill_id(n), "name": n, "category": SKILL_CATEGORIES[c], "category_key": c} for n, c in SKILLS]


INDUSTRIES = [
    "Aerospace and defense",
    "Agriculture, food and beverage",
    "Automotive",
    "Aviation",
    "Banking and capital markets",
    "Care, personal and social services",
    "Chemicals",
    "Consumer goods, retail and wholesale",
    "Education, training and employment services",
    "Electricity",
    "Electronics",
    "Energy technology",
    "Engineering, construction and built environment",
    "Government, public sector and nonprofit organizations",
    "Healthcare",
    "Industrial solutions and manufacturing",
    "Information and technology services",
    "Institutional and private investors",
    "Insurance and asset management",
    "Media, entertainment and sport",
    "Mining and metals",
    "Oil and gas",
    "Professional services",
    "Real estate",
    "Supply chain, logistics and transportation",
    "Telecommunications",
    "Travel and tourism",
    "Water and waste management",
]


def _ind_norm(s):
    s = s.lower().replace("defence", "defense").replace("non-profit", "nonprofit").replace("&", "and")
    s = re.sub(r"[^a-z ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def match_industry(label: str):
    n = _ind_norm(label)
    for ind in INDUSTRIES:
        if _ind_norm(ind) == n:
            return "industry:" + slug(ind)
    return None


def industry_entities():
    return [{"id": "industry:" + slug(i), "type": "industry", "name": i} for i in INDUSTRIES]


# Figure 3.4/3.8/3.12 note: numbered industries 1..28 in this order.
INDUSTRY_BY_NUMBER = {i + 1: name for i, name in enumerate(INDUSTRIES)}

REGIONS = [
    "Central Asia",
    "Eastern Asia",
    "Europe",
    "Latin America and the Caribbean",
    "Middle East and Northern Africa",
    "Northern America",
    "South-eastern Asia",
    "Southern Asia",
    "Sub-Saharan Africa",
]


def match_region(label: str):
    n = re.sub(r"\s+", " ", label.replace("-", "-").strip()).lower()
    for r in REGIONS:
        if r.lower() == n:
            return "region:" + slug(r)
    return None


def region_entities():
    return [{"id": "region:" + slug(r), "type": "region", "name": r} for r in REGIONS]


def norm_job(s: str) -> str:
    s = s.lower().replace("’", "'").replace("*", "").replace("organisation", "organization")
    s = s.replace("labourers", "laborers").replace("devops engineers", "devops engineer")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def footnote_aliases(note: str, labels):
    """Labels marked with asterisks, mapped to the text of the matching footnote ('*** Door-to-door ...')."""
    notes = {}
    for m in re.finditer(r"(\*+)\s*([^;*]+)", note or ""):
        notes[len(m.group(1))] = m.group(2).strip().rstrip(".")
    out = {}
    for lab in labels:
        m = re.search(r"(\*+)$", lab)
        if m and len(m.group(1)) in notes:
            out[lab] = notes[len(m.group(1))]
    return out
