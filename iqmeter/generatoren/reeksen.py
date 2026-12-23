"""Getallen- en letterreeksen (vloeibaar redeneren).

Regelcheck (eenduidigheid): een oplosser probeert alle regelfamilies op de getoonde
termen. Elke familie die exact past, voorspelt een volgende term. De vraag wordt
alleen opgenomen als ALLE passende families hetzelfde antwoord geven.

Moeilijkheid (aanname, volgens regelcomplexiteit; Arendasy & Sommer: aantal regels,
regelcomplexiteit, periodiciteit):
  rekenkundig −1,9 · meetkundig −1,2 · tweede orde −0,5 · x·p+q 0,0 · som van vorige twee 0,2
  afwisselend +a/×b 0,9 · twee verweven reeksen 0,6–1,4. Grote getallen +0,2.
"""
from __future__ import annotations

import random
import string

from .common import clamp, item, keuze, open_

ALFABET = string.ascii_uppercase


# ---------------------------------------------------------------- oplosser
def _arith(t):
    d = t[1] - t[0]
    return all(t[i + 1] - t[i] == d for i in range(len(t) - 1)), (t[-1] + d)


def _geom(t):
    if t[0] == 0 or any(x == 0 for x in t):
        return False, None
    if t[1] % t[0]:
        return False, None
    r = t[1] // t[0]
    if r in (0, 1):
        return False, None
    return all(t[i + 1] == t[i] * r for i in range(len(t) - 1)), t[-1] * r


def _second(t):
    d = [t[i + 1] - t[i] for i in range(len(t) - 1)]
    ok, nxt = _arith(d) if len(d) >= 3 else (False, None)
    return ok, (t[-1] + nxt) if ok else None


def _third(t):
    d = [t[i + 1] - t[i] for i in range(len(t) - 1)]
    if len(d) < 4:
        return False, None
    ok, nxt = _second(d)
    return ok, (t[-1] + nxt) if ok else None


def _linrec(t):
    # t[i+1] = p*t[i] + q, p geheel 2..5 of -1
    for p in (2, 3, 4, 5):
        q = t[1] - p * t[0]
        if all(t[i + 1] == p * t[i] + q for i in range(len(t) - 1)):
            return True, p * t[-1] + q
    return False, None


def _fib(t):
    if len(t) < 4:
        return False, None
    return all(t[i + 2] == t[i] + t[i + 1] for i in range(len(t) - 2)), t[-2] + t[-1]


def _alt_ops(t):
    # afwisselend twee bewerkingen uit {+a, -a, ×b}
    preds = []
    if len(t) < 5:
        return False, None
    for start in (0,):
        ops = []
        for i in (0, 1):
            x, y = t[i], t[i + 1]
            cand = [("+", y - x)]
            if x and y % x == 0 and y // x not in (0, 1):
                cand.append(("*", y // x))
            ops.append(cand)
        for o1 in ops[0]:
            for o2 in ops[1]:
                seq = [t[0]]
                for i in range(len(t) - 1 + 1):
                    op = o1 if i % 2 == 0 else o2
                    seq.append(seq[-1] + op[1] if op[0] == "+" else seq[-1] * op[1])
                if seq[:len(t)] == list(t):
                    preds.append(seq[len(t)])
        _ = start
    if preds and len(set(preds)) == 1:
        return True, preds[0]
    if preds:
        return True, None  # meerdere verklaringen -> dubbelzinnig
    return False, None


def _interleaved(t):
    if len(t) < 6:
        return False, None
    even, odd = t[0::2], t[1::2]
    nxt_is_even = len(t) % 2 == 0
    sub = even if nxt_is_even else odd
    preds = set()
    other = odd if nxt_is_even else even
    if not any(f(other)[0] for f in (_arith, _geom)):
        return False, None
    for f in (_arith, _geom):
        ok, p = f(sub)
        if ok:
            preds.add(p)
    if not preds:
        return False, None
    return True, preds.pop() if len(preds) == 1 else None


def _diff_geom(t):
    d = [t[i + 1] - t[i] for i in range(len(t) - 1)]
    ok, nxt = _geom(d) if len(d) >= 4 else (False, None)
    return ok, (t[-1] + nxt) if ok else None


def _cycle3(t):
    if len(t) < 7:
        return False, None
    cands = []
    for i in range(3):
        x, y = t[i], t[i + 1]
        c = [("+", y - x)]
        if x and y % x == 0 and y // x not in (0, 1):
            c.append(("*", y // x))
        cands.append(c)
    preds = set()
    for o1 in cands[0]:
        for o2 in cands[1]:
            for o3 in cands[2]:
                ops = [o1, o2, o3]
                seq = [t[0]]
                for i in range(len(t)):
                    op = ops[i % 3]
                    seq.append(seq[-1] + op[1] if op[0] == "+" else seq[-1] * op[1])
                if seq[:len(t)] == list(t):
                    preds.add(seq[len(t)])
    if not preds:
        return False, None
    return True, preds.pop() if len(preds) == 1 else None


FAMILIES = {"rekenkundig": _arith, "meetkundig": _geom, "tweede_orde": _second, "derde_orde": _third,
            "x_p_plus_q": _linrec, "fibonacci": _fib, "afwisselend": _alt_ops, "verweven": _interleaved,
            "verschil_meetkundig": _diff_geom, "cyclus3": _cycle3}


def solve(terms):
    """{familie: voorspelling} voor alle families die exact passen."""
    out = {}
    for name, f in FAMILIES.items():
        ok, p = f(list(terms))
        if ok:
            out[name] = p
    return out


def unambiguous(terms, answer) -> bool:
    preds = solve(terms)
    return bool(preds) and all(p == answer for p in preds.values())


# ---------------------------------------------------------------- generatoren
def _gen_number(rng: random.Random):
    kind = rng.choices(["rekenkundig", "meetkundig", "tweede_orde", "x_p_plus_q", "fibonacci", "afwisselend", "verweven_aa", "verweven_ag", "verweven_gg"],
                       weights=[10, 10, 14, 14, 8, 14, 12, 12, 6])[0]
    n = 6
    p = {"regel": kind}
    if kind == "rekenkundig":
        s, d = rng.randint(1, 40), rng.choice([2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 15])
        t = [s + d * i for i in range(n + 1)]
        b = -1.9 + (0.3 if d > 9 else 0.0)
        p.update(start=s, stap=d)
        why = f"Telkens +{d}."
    elif kind == "meetkundig":
        s, r = rng.randint(1, 6), rng.choice([2, 2, 3, 3, 4])
        n = 5 if r >= 3 else 6
        t = [s * r ** i for i in range(n + 1)]
        b = -1.2 + (0.2 if r >= 3 else 0.0)
        p.update(start=s, factor=r)
        why = f"Telkens × {r}."
    elif kind == "tweede_orde":
        s, d0, k = rng.randint(1, 20), rng.randint(1, 6), rng.choice([1, 2, 3, 4])
        t = [s]
        d = d0
        for _ in range(n):
            t.append(t[-1] + d)
            d += k
        b = -0.5 + (0.3 if k >= 3 else 0.0)
        p.update(start=s, eerste_verschil=d0, groei=k)
        why = f"De verschillen nemen telkens met {k} toe."
    elif kind == "x_p_plus_q":
        pp, q, s = rng.choice([2, 2, 3]), rng.choice([-3, -2, -1, 1, 2, 3, 4]), rng.randint(1, 5)
        t = [s]
        for _ in range(n):
            t.append(pp * t[-1] + q)
        b = 0.0 + (0.4 if pp == 3 else 0.0)
        p.update(start=s, maal=pp, plus=q)
        why = f"Elk getal = vorige × {pp} {'+' if q > 0 else '−'} {abs(q)}."
    elif kind == "fibonacci":
        a0, a1 = rng.randint(1, 9), rng.randint(2, 12)
        t = [a0, a1]
        while len(t) < n + 1:
            t.append(t[-1] + t[-2])
        b = 0.2
        p.update(start=[a0, a1])
        why = "Elk getal is de som van de twee vorige."
    elif kind == "afwisselend":
        a_, m = rng.randint(1, 6), rng.choice([2, 3])
        first_add = rng.random() < 0.5
        t = [rng.randint(1, 6)]
        for i in range(n):
            if (i % 2 == 0) == first_add:
                t.append(t[-1] + a_)
            else:
                t.append(t[-1] * m)
        b = 0.9 + (0.2 if m == 3 else 0.0)
        p.update(plus=a_, maal=m, eerst_plus=first_add)
        why = f"Afwisselend +{a_} en × {m}." if first_add else f"Afwisselend × {m} en +{a_}."
    else:  # verweven
        n = 7
        e_kind, o_kind = {"verweven_aa": ("a", "a"), "verweven_ag": ("g", "a"), "verweven_gg": ("g", "g")}[kind]
        if rng.random() < 0.5:
            e_kind, o_kind = o_kind, e_kind

        def mk(k):
            if k == "a":
                s, d = rng.randint(1, 30), rng.choice([-4, -3, -2, 2, 3, 4, 5, 6])
                if d < 0:
                    s += 30
                return [s + d * i for i in range(5)], f"{'+' if d > 0 else '−'}{abs(d)}"
            s, r = rng.randint(1, 4), rng.choice([2, 3])
            return [s * r ** i for i in range(5)], f"× {r}"
        ev, edesc = mk(e_kind)
        od, odesc = mk(o_kind)
        t = []
        for i in range(n + 1):
            t.append(ev[i // 2] if i % 2 == 0 else od[i // 2])
        b = {"verweven_aa": 0.6, "verweven_ag": 1.1, "verweven_gg": 1.4}[kind]
        p.update(even=edesc, oneven=odesc)
        why = f"Twee reeksen door elkaar: posities 1, 3, 5, … ({edesc}) en 2, 4, 6, … ({odesc})."
    shown, ans = t[:n], t[n]
    if max(t) > 999:
        b += 0.2
    return shown, ans, b, p, why


def number_series(seed: int, count: int, prefix="G-VL-GR"):
    rng = random.Random(seed)
    out, seen = [], set()
    tries = 0
    while len(out) < count and tries < count * 50:
        tries += 1
        shown, ans, b, p, why = _gen_number(rng)
        if any(x < 0 for x in shown) or ans < 0 or ans > 99999 or tuple(shown) in seen:
            continue
        if not unambiguous(shown, ans):
            continue
        seen.add(tuple(shown))
        inh, sl = open_("Welk getal volgt? " + ", ".join(str(x) for x in shown) + ", …", ans)
        a = 1.1 if p["regel"] == "rekenkundig" else 1.4
        out.append(item(f"{prefix}-{len(out) + 1:04d}", "vloeibaar", "getallenreeks", a, clamp(b + rng.gauss(0, 0.05)), 90, 40, False,
                        inh, sl, why + f" → {ans}.", "getallenreeks/1", p, seed, {"methode": "regelcheck", "resultaat": "eenduidig", "families_getest": list(FAMILIES)}))
    return out


def letter_series(seed: int, count: int, prefix="G-VL-LR"):
    rng = random.Random(seed)
    out, seen = [], set()
    tries = 0
    while len(out) < count and tries < count * 80:
        tries += 1
        kind = rng.choice(["stap", "stap", "groeiend", "verweven"])
        if kind == "stap":
            d = rng.choice([2, 3, 4, 5])
            s = rng.randint(0, 25 - 5 * d)
            pos = [s + d * i for i in range(6)]
            b = -1.0 + 0.15 * (d - 2)
            why = f"Telkens {d} letters verder."
        elif kind == "groeiend":
            s = rng.randint(0, 4)
            pos, d = [s], 1
            for _ in range(5):
                pos.append(pos[-1] + d)
                d += 1
            if pos[-1] > 25:
                continue
            b = 0.3
            why = "De sprong wordt telkens één letter groter (+1, +2, +3, …)."
        else:
            d1, d2 = rng.choice([1, 2, 3]), rng.choice([-1, -2, 2, 3])
            s1, s2 = rng.randint(0, 6), rng.randint(10, 18)
            ev = [s1 + d1 * i for i in range(4)]
            od = [s2 + d2 * i for i in range(4)]
            pos = [ev[0], od[0], ev[1], od[1], ev[2], od[2], ev[3]]
            if min(pos) < 0 or max(pos) > 25:
                continue
            b = 1.0
            why = "Twee letterreeksen door elkaar."
        shown, ans = pos[:-1], pos[-1]
        if min(pos) < 0 or max(pos) > 25 or tuple(shown) in seen or not unambiguous(shown, ans):
            continue
        seen.add(tuple(shown))
        dis = set()
        for delta in (-6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6):
            v = ans + delta
            if 0 <= v <= 25 and v != ans:
                dis.add(v)
        near = sorted(dis, key=lambda v: abs(v - ans))[:7]
        dis = rng.sample(near, 5)
        letters = [ALFABET[x] for x in [ans] + dis]
        rng.shuffle(letters)
        inh, sl = keuze("Welke letter volgt? " + ", ".join(ALFABET[x] for x in shown) + ", …", letters, letters.index(ALFABET[ans]))
        out.append(item(f"{prefix}-{len(out) + 1:04d}", "vloeibaar", "letterreeks", 1.3, clamp(b + rng.gauss(0, 0.05)), 60, 25, False, inh, sl,
                        why + f" → {ALFABET[ans]}.", "letterreeks/1", {"regel": kind}, seed,
                        {"methode": "regelcheck", "resultaat": "eenduidig"}))
    return out


def number_series_hard(seed: int, count: int, prefix="G-VL-GZ"):
    """Moeilijke reeksen: verschillen vormen een meetkundige reeks (b ≈ 1,5) of een cyclus van drie
    bewerkingen (b ≈ 1,9). Zelfde regelcheck als number_series."""
    rng = random.Random(seed)
    out, seen = [], set()
    tries = 0
    while len(out) < count and tries < count * 80:
        tries += 1
        if rng.random() < 0.5:
            s0, d0, r = rng.randint(1, 20), rng.randint(1, 4), rng.choice([2, 3])
            t = [s0]
            d = d0
            for _ in range(6):
                t.append(t[-1] + d)
                d *= r
            n, b, kind = 6, 1.5 + (0.2 if r == 3 else 0.0), "verschil_meetkundig"
            why = f"De verschillen worden telkens × {r}."
        else:
            ops = []
            for _ in range(3):
                ops.append(("*", rng.choice([2, 3])) if rng.random() < 0.4 else ("+", rng.randint(1, 9)))
            if all(o[0] == "+" for o in ops):
                continue
            t = [rng.randint(1, 5)]
            for i in range(8):
                o = ops[i % 3]
                t.append(t[-1] * o[1] if o[0] == "*" else t[-1] + o[1])
            n, b, kind = 8, 1.9, "cyclus3"
            why = "Drie bewerkingen herhalen zich: " + ", ".join(("× " if o[0] == "*" else "+") + str(o[1]) for o in ops) + "."
        shown, ans = t[:n], t[n]
        if ans > 99999 or tuple(shown) in seen or not unambiguous(shown, ans):
            continue
        seen.add(tuple(shown))
        inh, sl = open_("Welk getal volgt? " + ", ".join(str(x) for x in shown) + ", …", ans)
        out.append(item(f"{prefix}-{len(out) + 1:04d}", "vloeibaar", "getallenreeks", 1.4, clamp(b + rng.gauss(0, 0.1)), 120, 60, False,
                        inh, sl, why + f" → {ans}.", "getallenreeks_moeilijk/1", {"regel": kind}, seed,
                        {"methode": "regelcheck", "resultaat": "eenduidig", "families_getest": list(FAMILIES)}))
    return out
