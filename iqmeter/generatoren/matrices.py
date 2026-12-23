"""3×3-matrices (vloeibaar redeneren), procedureel.

Kenmerken: vorm, aantal (1–3), vulling, draaiing (alleen bij pijlen).
Regels per kenmerk: constant · per rij constant · per kolom constant ·
progressie over de kolommen · distributie (elke rij bevat de drie waarden één keer).

Regelcheck: voor elk kenmerk worden alle regels getest op de 8 zichtbare vakken;
alle passende regels moeten dezelfde waarde voor het ontbrekende vak geven.
Afleiders verschillen van het juiste vak in één (soms twee) kenmerk(en), zodat
alleen het juiste vak alle regels volgt.

Moeilijkheid (aanname; Carpenter, Just & Shell 1990; Embretson 1998: aantal regels en
regeltype bepalen de moeilijkheid): b = −2,3 + 0,75 per variërend kenmerk
+ 0,45 per distributieregel + 0,3 bij draaiing.
"""
from __future__ import annotations

import itertools
import random

from .common import clamp, item, keuze

VORMEN = ["cirkel", "vierkant", "driehoek", "ruit", "ster", "kruis"]
VULLINGEN = ["zwart", "grijs", "wit"]
AANTALLEN = [1, 2, 3]
DRAAI = [0, 90, 180, 270]
RULES = ["rij", "kolom", "progressie", "distributie"]


def _grid_for(rule, values, rng):
    """3×3 waarden (rij-major) voor één kenmerk volgens de regel."""
    v = list(values)
    if rule == "constant":
        return [v[0]] * 9
    if rule == "rij":
        return [v[r] for r in range(3) for _ in range(3)]
    if rule == "kolom":
        return [v[c] for _ in range(3) for c in range(3)]
    if rule == "distributie":
        perm = [v[:], v[1:] + v[:1], v[2:] + v[:2]]
        rng.shuffle(perm)
        return [perm[r][c] for r in range(3) for c in range(3)]
    raise ValueError(rule)


def _consistent_predictions(vals8, domain, numeric_step=None):
    """Voorspellingen voor vak 9 van alle regels die op de 8 zichtbare vakken passen."""
    g = vals8 + [None]
    preds = set()
    rows = [g[0:3], g[3:6], g[6:9]]
    cols = [g[0::3], g[1::3], g[2::3]]
    # constant
    if len(set(vals8)) == 1:
        preds.add(vals8[0])
    # rij constant
    if len(set(rows[0])) == 1 and len(set(rows[1])) == 1 and rows[2][0] == rows[2][1]:
        preds.add(rows[2][0])
    # kolom constant
    if len(set(cols[0])) == 1 and len(set(cols[1])) == 1 and cols[2][0] == cols[2][1]:
        preds.add(cols[2][0])
    # distributie per rij (en kolom): elke rij een permutatie van dezelfde 3 waarden
    s0 = set(rows[0])
    if len(s0) == 3 and set(rows[1]) == s0 and len(set(rows[2][:2])) == 2 and set(rows[2][:2]) <= s0:
        preds.add((s0 - set(rows[2][:2])).pop())
    c0 = set(cols[0])
    if len(c0) == 3 and set(cols[1]) == c0 and len(set(cols[2][:2])) == 2 and set(cols[2][:2]) <= c0:
        preds.add((c0 - set(cols[2][:2])).pop())
    # progressie over kolommen (zelfde stap in elke rij)
    if numeric_step is not None:
        steps = set()
        ok = True
        for r in rows[:2]:
            d1, d2 = numeric_step(r[0], r[1]), numeric_step(r[1], r[2])
            if d1 != d2:
                ok = False
            steps.add(d1)
        d = numeric_step(rows[2][0], rows[2][1])
        if ok and len(steps) == 1 and d in steps:
            preds.add(numeric_step(rows[2][1], None, d))
        # progressie over rijen
        steps, ok = set(), True
        for c in cols[:2]:
            d1, d2 = numeric_step(c[0], c[1]), numeric_step(c[1], c[2])
            if d1 != d2:
                ok = False
            steps.add(d1)
        d = numeric_step(cols[2][0], cols[2][1])
        if ok and len(steps) == 1 and d in steps:
            preds.add(numeric_step(cols[2][1], None, d))
    return {p for p in preds if p in domain}


def _count_step(x, y, d=None):
    return y - x if d is None else x + d


def _rot_step(x, y, d=None):
    return (y - x) % 360 if d is None else (x + d) % 360


def _make(rng: random.Random):
    use_rot = rng.random() < 0.3
    attrs = ["vorm", "aantal", "vul"] + (["rot"] if use_rot else [])
    if use_rot:
        attrs.remove("vorm")
    n_vary = rng.choices([1, 2, 3], weights=[3, 4, 3])[0]
    n_vary = min(n_vary, len(attrs))
    vary = rng.sample(attrs, n_vary)
    grids, rules = {}, {}
    for a in attrs:
        if a == "vorm":
            vals = rng.sample(VORMEN, 3)
        elif a == "vul":
            vals = rng.sample(VULLINGEN, 3)
        elif a == "aantal":
            vals = AANTALLEN[:]
        else:
            start = rng.choice(DRAAI)
            vals = None
        if a not in vary:
            rule = "constant"
            if a == "aantal":
                vals = [rng.choice(AANTALLEN)]
            if a == "rot":
                vals = [rng.choice(DRAAI)]
            grids[a] = _grid_for("constant", vals, rng)
        else:
            if a in ("aantal", "rot"):
                rule = rng.choice(["progressie", "distributie", "rij", "kolom"])
            else:
                rule = rng.choice(["distributie", "rij", "kolom", "distributie"])
            if rule == "progressie":
                if a == "aantal":
                    grids[a] = [1 + c for _ in range(3) for c in range(3)]
                else:
                    step = rng.choice([90, 45]) if False else 90
                    base = [rng.choice(DRAAI) for _ in range(3)]
                    grids[a] = [(base[r] + step * c) % 360 for r in range(3) for c in range(3)]
            else:
                if a == "rot":
                    vals = rng.sample(DRAAI, 3)
                elif a == "aantal":
                    vals = rng.sample([1, 2, 3, 4], 3)
                grids[a] = _grid_for(rule, vals, rng)
        rules[a] = rule
    if use_rot:
        grids["vorm"] = ["pijl"] * 9
        rules["vorm"] = "constant"
        attrs.append("vorm")
    cells = [{"v": grids["vorm"][i], "vul": grids["vul"][i], "n": grids["aantal"][i], "rot": grids.get("rot", [0] * 9)[i]} for i in range(9)]
    return cells, rules, vary, use_rot


DOMAINS = {"vorm": VORMEN + ["pijl"], "vul": VULLINGEN, "aantal": [1, 2, 3, 4], "rot": DRAAI}
STEPS = {"aantal": _count_step, "rot": _rot_step}


def _unambiguous(cells, answer, use_rot):
    for a in ("vorm", "vul", "aantal") + (("rot",) if use_rot else ()):
        key = {"vorm": "v", "vul": "vul", "aantal": "n", "rot": "rot"}[a]
        vals8 = [c[key] for c in cells[:8]]
        preds = _consistent_predictions(vals8, DOMAINS[a], STEPS.get(a))
        if preds != {answer[key]}:
            return False
    return True


def _cel(c):
    return {"vormen": [{"v": c["v"], "vul": c["vul"], "n": c["n"], "rot": c["rot"]}]}


def _distractors(rng, ans, use_rot, k=7):
    keys = ["v", "vul", "n"] + (["rot"] if use_rot else [])
    alts = {"v": VORMEN if not use_rot else ["pijl"], "vul": VULLINGEN, "n": [1, 2, 3, 4], "rot": DRAAI}
    pool = []
    for key in keys:
        for val in alts[key]:
            if val != ans[key]:
                d = dict(ans)
                d[key] = val
                pool.append(d)
    for k1, k2 in itertools.combinations(keys, 2):
        for _ in range(2):
            d = dict(ans)
            d[k1] = rng.choice([x for x in alts[k1] if x != ans[k1]] or [ans[k1]])
            d[k2] = rng.choice([x for x in alts[k2] if x != ans[k2]] or [ans[k2]])
            if d != ans:
                pool.append(d)
    rng.shuffle(pool)
    out, seen = [], {tuple(sorted(ans.items()))}
    # eerst enkelvoudige afwijkingen (plausibel), daarna dubbele
    pool.sort(key=lambda d: sum(d[x] != ans[x] for x in keys))
    for d in pool:
        t = tuple(sorted(d.items()))
        if t not in seen and not (d["v"] == "pijl" and False):
            seen.add(t)
            out.append(d)
        if len(out) == k:
            break
    return out


def matrices(seed: int, count: int, prefix="G-VL-MX"):
    rng = random.Random(seed)
    out, seen = [], set()
    tries = 0
    while len(out) < count and tries < count * 60:
        tries += 1
        cells, rules, vary, use_rot = _make(rng)
        ans = cells[8]
        sig = tuple(tuple(sorted(c.items())) for c in cells)
        if sig in seen or not _unambiguous(cells, ans, use_rot):
            continue
        dis = _distractors(rng, ans, use_rot)
        if len(dis) < 7:
            continue
        seen.add(sig)
        opts = [ans] + dis
        rng.shuffle(opts)
        n_dist = sum(1 for a in vary if rules[a] == "distributie")
        b = -2.3 + 0.75 * len(vary) + 0.45 * n_dist + (0.3 if use_rot else 0.0)
        fig = {"soort": "matrix", "cellen": [_cel(c) for c in cells[:8]] + [None]}
        inh, sl = keuze("Welk vak hoort op de plaats van het vraagteken?", [_cel(o) for o in opts], opts.index(ans), fig, True)
        uitleg = "; ".join(f"{a}: {rules[a]}" for a in sorted(rules) if a in vary) or "alles constant"
        out.append(item(f"{prefix}-{len(out) + 1:04d}", "vloeibaar", "matrix", 1.4, clamp(b + rng.gauss(0, 0.1)), 90, 45, False, inh, sl,
                        f"Regels: {uitleg}.", "matrix/1", {"varierend": vary, "regels": rules, "draaiing": use_rot}, seed,
                        {"methode": "regelcheck", "resultaat": "eenduidig per kenmerk"}))
    return out
