"""Radar (spider) charts with rotated, overprinted labels (Figure 3.9)."""
from __future__ import annotations

import math

from pdfgeom import Box, cx, cy, page


def dedup_chars(chs):
    out = []
    for c in chs:
        if any(s["text"] == c["text"] and abs(s["x0"] - c["x0"]) < 0.3 and abs(s["top"] - c["top"]) < 0.3 for s in out):
            continue
        out.append(c)
    return out


def rotated_tokens(chs):
    """Join chars into tokens along their own baseline direction (handles rotated text)."""
    items = []
    for c in chs:
        a, b, _, _, e, f = c["matrix"]
        n = math.hypot(a, b) or 1
        items.append({"c": c, "dir": (round(a / n, 2), round(b / n, 2)), "o": (e, f), "size": n})
    used = set()
    tokens = []
    for i, it in enumerate(sorted(items, key=lambda t: (t["dir"], t["o"][0] * t["dir"][0] + t["o"][1] * t["dir"][1]))):
        pass
    # greedy chaining: start from chars with no predecessor
    def nxt(it):
        best = None
        for j, ot in enumerate(items):
            if j in used or ot is it or ot["dir"] != it["dir"]:
                continue
            dx, dy = ot["o"][0] - it["o"][0], ot["o"][1] - it["o"][1]
            along = dx * it["dir"][0] + dy * it["dir"][1]
            perp = abs(-dx * it["dir"][1] + dy * it["dir"][0])
            if 0 < along < it["size"] * 0.9 and perp < it["size"] * 0.25:
                if best is None or along < best[0]:
                    best = (along, j)
        return best[1] if best else None

    def has_pred(k):
        it = items[k]
        for ot in items:
            if ot is it or ot["dir"] != it["dir"]:
                continue
            dx, dy = it["o"][0] - ot["o"][0], it["o"][1] - ot["o"][1]
            along = dx * it["dir"][0] + dy * it["dir"][1]
            perp = abs(-dx * it["dir"][1] + dy * it["dir"][0])
            if 0 < along < ot["size"] * 0.9 and perp < ot["size"] * 0.25:
                return True
        return False

    for k in range(len(items)):
        if k in used or has_pred(k):
            continue
        chain = [k]
        used.add(k)
        while True:
            j = nxt(items[chain[-1]])
            if j is None:
                break
            chain.append(j)
            used.add(j)
        cs = [items[j]["c"] for j in chain]
        tokens.append({"text": "".join(c["text"] for c in cs), "x": sum(cx(c) for c in cs) / len(cs), "y": sum(cy(c) for c in cs) / len(cs), "dir": items[k]["dir"], "chars": cs})
    return tokens
