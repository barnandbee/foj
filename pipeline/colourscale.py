"""Invert a heatmap's printed colour scale for cells that print no number.

The scale is modelled as piecewise-linear in RGB between three stops placed at the
legend's printed values (min, mid, max). Stops are fitted on a sibling heatmap that
prints its numbers, and the inversion is validated against those printed numbers.
"""
from __future__ import annotations

import math


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class Scale:
    def __init__(self, stops):
        # stops: list of (value, (r,g,b)) ascending by value
        self.stops = sorted(stops)

    def colour(self, v):
        s = self.stops
        if v <= s[0][0]:
            return s[0][1]
        for (v0, c0), (v1, c1) in zip(s, s[1:]):
            if v <= v1:
                return lerp(c0, c1, (v - v0) / (v1 - v0))
        return s[-1][1]

    def invert(self, c):
        """Value whose colour is closest to c, and the distance (colour units)."""
        best = (None, 9)
        for (v0, c0), (v1, c1) in zip(self.stops, self.stops[1:]):
            d = tuple(y - x for x, y in zip(c0, c1))
            dd = sum(x * x for x in d)
            t = sum((ci - ai) * di for ci, ai, di in zip(c, c0, d)) / dd if dd else 0
            t = max(0.0, min(1.0, t))
            p = lerp(c0, c1, t)
            dist = math.sqrt(sum((x - y) ** 2 for x, y in zip(p, c)))
            if dist < best[1]:
                best = (v0 + (v1 - v0) * t, dist)
        return best

    def rescaled(self, values):
        """Same colours, stops moved to new legend values (e.g. 0/29/57 instead of 0/24/48)."""
        return Scale([(v, c) for v, (_, c) in zip(values, self.stops)])


def fit_stops(samples, stop_values, iters=4000):
    """Fit stop colours to (printed value, colour) samples by least squares per channel.

    For a piecewise-linear path with fixed knot positions this is linear least squares
    in the stop colours; solved per channel with normal equations.
    """
    n = len(stop_values)
    rows = []
    for v, c in samples:
        w = [0.0] * n
        for i in range(n - 1):
            v0, v1 = stop_values[i], stop_values[i + 1]
            if v0 <= v <= v1 or (i == 0 and v < v0) or (i == n - 2 and v > v1):
                t = (v - v0) / (v1 - v0)
                t = max(0.0, min(1.0, t))
                w[i] = 1 - t
                w[i + 1] = t
                break
        rows.append((w, c))
    stops = []
    cols = []
    for ch in range(3):
        # normal equations A^T A x = A^T b
        ata = [[0.0] * n for _ in range(n)]
        atb = [0.0] * n
        for w, c in rows:
            for i in range(n):
                atb[i] += w[i] * c[ch]
                for j in range(n):
                    ata[i][j] += w[i] * w[j]
        cols.append(_solve(ata, atb))
    for i, v in enumerate(stop_values):
        stops.append((v, tuple(min(1.0, max(0.0, cols[ch][i])) for ch in range(3))))
    return Scale(stops)


def _solve(a, b):
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        if abs(m[i][i]) < 1e-12:
            continue
        for r in range(n):
            if r != i:
                f = m[r][i] / m[i][i]
                for k in range(i, n + 1):
                    m[r][k] -= f * m[i][k]
    return [m[i][n] / m[i][i] if abs(m[i][i]) > 1e-12 else 0 for i in range(n)]


class EmpiricalScale:
    """Colour path built from cells that print their value.

    Anchors are the mean colour of all cells printing the same (rounded) value, expressed
    as a fraction of the legend maximum, so the same path can be reused by a sibling
    heatmap that has a different printed legend range.
    """

    def __init__(self, samples, vmin, vmax):
        from collections import defaultdict

        by = defaultdict(list)
        for v, c in samples:
            by[v].append(c)
        self.vmin, self.vmax = vmin, vmax
        self.anchors = []
        for v in sorted(by):
            cs = by[v]
            mean = tuple(sum(c[i] for c in cs) / len(cs) for i in range(3))
            self.anchors.append(((v - vmin) / (vmax - vmin), mean))

    def invert_f(self, c):
        best = (None, 9)
        a = self.anchors
        for (f0, c0), (f1, c1) in zip(a, a[1:]):
            d = tuple(y - x for x, y in zip(c0, c1))
            dd = sum(x * x for x in d)
            t = sum((ci - ai) * di for ci, ai, di in zip(c, c0, d)) / dd if dd else 0
            t = max(0.0, min(1.0, t))
            p = lerp(c0, c1, t)
            dist = math.sqrt(sum((x - y) ** 2 for x, y in zip(p, c)))
            if dist < best[1] - 1e-9:
                best = (f0 + (f1 - f0) * t, dist)
        return best

    def invert(self, c, vmin=None, vmax=None):
        vmin = self.vmin if vmin is None else vmin
        vmax = self.vmax if vmax is None else vmax
        f, dist = self.invert_f(c)
        return vmin + f * (vmax - vmin), dist


def shading_stops(pno, name="/Sh0"):
    """Colour stops of a page's legend gradient (axial shading with a stitching function)."""
    import pypdf

    from pdfgeom import PDF_PATH

    r = shading_stops._reader = getattr(shading_stops, "_reader", None) or pypdf.PdfReader(str(PDF_PATH))
    sh = r.pages[pno - 1]["/Resources"]["/Shading"][name].get_object()
    fn = sh["/Function"].get_object()
    subs = [f.get_object() for f in fn["/Functions"]]
    cols = [tuple(float(x) for x in subs[0]["/C0"])] + [tuple(float(x) for x in f["/C1"]) for f in subs]
    return cols


class StopScale:
    """Evenly spaced colour stops mapped onto printed legend values.

    breaks: legend values at which the stop index is pinned, e.g. {0: 0, 10: 57}
    or for a diverging legend {0: -21, 5: 0, 10: 88}. Between pins, stops are linear in value.
    """

    def __init__(self, stops, pins):
        self.stops = stops
        self.pins = sorted(pins.items())  # (stop index, value)
        n = len(stops) - 1
        # value of each stop index
        vals = []
        for i in range(n + 1):
            for (i0, v0), (i1, v1) in zip(self.pins, self.pins[1:]):
                if i0 <= i <= i1:
                    vals.append(v0 + (v1 - v0) * (i - i0) / (i1 - i0))
                    break
        self.vals = vals

    def invert(self, c):
        best = (None, 9)
        for i in range(len(self.stops) - 1):
            c0, c1 = self.stops[i], self.stops[i + 1]
            d = tuple(y - x for x, y in zip(c0, c1))
            dd = sum(x * x for x in d)
            t = sum((ci - ai) * di for ci, ai, di in zip(c, c0, d)) / dd if dd else 0
            t = max(0.0, min(1.0, t))
            p = lerp(c0, c1, t)
            dist = math.sqrt(sum((x - y) ** 2 for x, y in zip(p, c)))
            if dist < best[1] - 1e-9:
                best = (self.vals[i] + (self.vals[i + 1] - self.vals[i]) * t, dist)
        return best
