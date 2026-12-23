"""Kwantitatief redeneren: sjablonen met parameters, antwoord altijd een positief geheel getal.

Regelcheck: het antwoord wordt berekend en gecontroleerd (geheel, positief, < 100000),
en elke tekst komt maar één keer voor. Moeilijkheid per sjabloon (aanname), met een
kleine toeslag voor 'lastige' getallen.

Eerlijke kanttekening: wie een sjabloon herkent, wordt er sneller in. Daarom veel
sjablonen en per sjabloon een beperkt aantal varianten.
"""
from __future__ import annotations

import random

from .common import clamp, item, open_


def _t_korting(rng):
    p = rng.choice([40, 60, 80, 120, 160, 200, 240])
    pct = rng.choice([10, 20, 25, 30, 40, 50, 75])
    ans = p * (100 - pct) / 100
    if ans != int(ans):
        return None
    return (f"Een jas van € {p} krijgt {pct}% korting. Hoeveel euro betaal je?", int(ans),
            -1.3 + (0.3 if pct not in (25, 50) else 0), f"{pct}% van {p} = {p * pct // 100}; {p} − {p * pct // 100} = {int(ans)}.")


def _t_opeenvolgend(rng):
    p = rng.choice([100, 200, 400, 500, 1000])
    up, down = rng.choice([(10, 10), (20, 20), (25, 20), (50, 50), (20, 25), (10, 20)])
    mid = p * (100 + up) / 100
    ans = mid * (100 - down) / 100
    if ans != int(ans) or mid != int(mid):
        return None
    return (f"Een prijs van € {p} stijgt eerst met {up}% en daalt daarna met {down}%. Wat is de eindprijs in euro?", int(ans),
            0.7, f"{p} × {1 + up / 100:g} = {mid:g}; × {1 - down / 100:g} = {ans:g} (niet terug naar {p}).")


def _t_recept(rng):
    pers = rng.choice([2, 4, 6])
    g = rng.choice([150, 180, 240, 300, 360, 450])
    new = rng.choice([3, 5, 8, 9, 10, 12])
    ans = g * new / pers
    if ans != int(ans) or new == pers:
        return None
    return (f"Een recept voor {pers} personen vraagt {g} gram bloem. Hoeveel gram heb je nodig voor {new} personen?", int(ans),
            -0.8 + (0.3 if new % pers else 0), f"{g} / {pers} × {new} = {int(ans)}.")


def _t_werk(rng):
    n = rng.choice([2, 3, 4, 6])
    t = rng.choice([2, 3, 4, 6, 8, 9, 12])
    m = rng.choice([1, 2, 3, 4, 6, 8, 12])
    ans = n * t / m
    if ans != int(ans) or m == n:
        return None
    return (f"{n} schilders verven een gebouw in {t} dagen. Hoeveel dagen doen {m} schilders erover, aan hetzelfde tempo?", int(ans),
            0.0 + (0.3 if m > n else 0), f"{n} × {t} = {n * t} schildersdagen; / {m} = {int(ans)}.")


HARM = [(30, 60, 40), (40, 60, 48), (20, 30, 24), (60, 90, 72), (30, 90, 45), (40, 120, 60), (45, 90, 60), (50, 75, 60), (60, 120, 80),
        (24, 40, 30), (36, 45, 40), (70, 105, 84), (80, 120, 96), (30, 120, 48), (90, 135, 108), (60, 60 * 3, 90)]


def _t_snelheid(rng):
    v1, v2, ans = rng.choice(HARM)
    d = rng.choice([30, 60, 90, 120, 180])
    if rng.random() < 0.5:
        v1, v2 = v2, v1
    return (f"Je rijdt {d} km aan {v1} km/u en daarna {d} km aan {v2} km/u. Wat is je gemiddelde snelheid over de hele rit, in km/u?", ans,
            1.4, f"Gemiddelde = totale afstand / totale tijd = {2 * d} / ({d}/{v1} + {d}/{v2}) = {ans} (niet het gemiddelde van {v1} en {v2}).", frozenset((v1, v2)))


def _t_dobbel(rng):
    s = rng.choice([3, 4, 5, 6, 7, 8, 9, 10, 11])
    ans = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == s)
    return (f"Je gooit twee gewone dobbelstenen. Bij hoeveel van de 36 mogelijke uitkomsten is de som precies {s}?", ans,
            0.6 + (0.2 if s in (6, 8) else 0), f"Tel de combinaties: {ans}.", s)


def _t_munten(rng):
    import math
    n = rng.choice([3, 4, 5])
    k = rng.randint(1, n - 1)
    ans = math.comb(n, k)
    return (f"Je gooit {n} munten tegelijk. Bij hoeveel van de {2 ** n} mogelijke uitkomsten heb je precies {k} keer kop?", ans,
            0.9 + 0.2 * (n - 3), f"Aantal manieren om {k} van {n} te kiezen = {ans}.", (n, k))


def _t_leeftijd(rng):
    b_ = rng.randint(4, 15)
    f = rng.choice([2, 3, 4])
    a_ = f * b_
    y = rng.randint(2, 12)
    num = a_ + y
    den = b_ + y
    if num % den:
        return None
    g = num // den
    if g == f or g < 2:
        return None
    return (f"Anna is nu {f} keer zo oud als haar zoon. Over {y} jaar is ze {g} keer zo oud als hij. Hoe oud is de zoon nu?", b_,
            1.5, f"{f}·x + {y} = {g}·(x + {y}) → x = {b_}.")


def _t_verhouding(rng):
    a, b = rng.choice([(1, 2), (2, 3), (3, 5), (1, 4), (3, 4), (2, 5), (4, 5)])
    t = (a + b) * rng.choice([10, 20, 25, 30, 40, 50, 60])
    return (f"Twee mensen verdelen € {t} in de verhouding {a} : {b}. Hoeveel euro krijgt degene met het grootste deel?", t * b // (a + b),
            -0.3 + (0.2 if a + b > 6 else 0), f"{t} / {a + b} × {b} = {t * b // (a + b)}.")


def _t_eenheden(rng):
    v = rng.choice([36, 54, 72, 90, 108, 126, 144])
    s = rng.choice([5, 10, 20, 30])
    ans = v * 1000 * s / 3600
    if ans != int(ans):
        return None
    return (f"Een auto rijdt {v} km/u. Hoeveel meter legt hij af in {s} seconden?", int(ans), 0.6,
            f"{v} km/u = {v / 3.6:g} m/s; × {s} = {int(ans)} m.")


def _t_groei(rng):
    p = rng.choice([100, 200, 400, 500, 1000, 2000])
    pct = rng.choice([10, 20, 50])
    yrs = rng.choice([2, 3])
    ans = p * (1 + pct / 100) ** yrs
    if abs(ans - round(ans)) > 1e-9:
        return None
    return (f"Een bedrag van € {p} groeit elk jaar met {pct}% (rente op rente). Hoeveel euro is het na {yrs} jaar?", int(round(ans)),
            0.5 + 0.2 * (yrs - 2), f"{p} × {1 + pct / 100:g}^{yrs} = {int(round(ans))}.")


def _t_vergelijking(rng):
    x = rng.randint(3, 30)
    m = rng.choice([2, 3, 4, 5, 6])
    c = rng.randint(1, 20)
    return (f"Ik denk aan een getal. Ik vermenigvuldig het met {m} en tel er {c} bij op. Dat geeft {m * x + c}. Aan welk getal dacht ik?", x,
            -1.0 + (0.2 if m > 4 else 0), f"({m * x + c} − {c}) / {m} = {x}.")


KRANEN = [(6, 3, 2), (12, 6, 4), (10, 15, 6), (20, 30, 12), (12, 4, 3), (30, 20, 12), (15, 10, 6), (24, 12, 8), (18, 9, 6), (40, 60, 24),
          (36, 12, 9), (28, 21, 12), (45, 30, 18), (60, 30, 20), (14, 35, 10), (20, 5, 4)]


def _t_kranen(rng):
    a, b, ans = rng.choice(KRANEN)
    return (f"Kraan A vult een bad in {a} minuten, kraan B in {b} minuten. Hoeveel minuten duurt het als beide kranen samen lopen?", ans,
            1.3, f"Samen per minuut 1/{a} + 1/{b} = 1/{ans}.", frozenset((a, b)))


def _t_gemiddelde(rng):
    n = rng.choice([4, 5])
    target = rng.randint(6, 9)
    vals = [rng.randint(4, 10) for _ in range(n - 1)]
    last = target * n - sum(vals)
    if not 1 <= last <= 10:
        return None
    return (f"Je had op {n - 1} toetsen de punten {', '.join(map(str, vals))} (op 10). Hoeveel moet je op de volgende toets halen om gemiddeld precies {target} te hebben?",
            last, 0.2, f"Nodig totaal {target} × {n} = {target * n}; min {sum(vals)} = {last}.")


TEMPLATES = {"korting": _t_korting, "opeenvolgend_pct": _t_opeenvolgend, "recept": _t_recept, "werk": _t_werk, "gem_snelheid": _t_snelheid,
             "dobbelstenen": _t_dobbel, "munten": _t_munten, "leeftijd": _t_leeftijd, "verhouding": _t_verhouding, "eenheden": _t_eenheden,
             "groei": _t_groei, "vergelijking": _t_vergelijking, "kranen": _t_kranen, "gemiddelde": _t_gemiddelde}


def kwantitatief(seed: int, per_template: int = 30, prefix="G-KW"):
    rng = random.Random(seed)
    out, seen = [], set()
    for name, fn in TEMPLATES.items():
        made, tries = 0, 0
        while made < per_template and tries < 600:
            tries += 1
            r = fn(rng)
            if not r:
                continue
            text, ans, b, why = r[:4]
            # inhoudelijke sleutel: vragen die op hetzelfde neerkomen (zelfde snelheden, zelfde kranen,
            # zelfde dobbelsteensom) gelden als dezelfde vraag, ook met een andere afstand of tekst
            key = (name, r[4]) if len(r) > 4 else text
            if key in seen or not (isinstance(ans, int) and 0 < ans < 100000):
                continue
            seen.add(key)
            made += 1
            inh, sl = open_(text, ans)
            out.append(item(f"{prefix}-{len(out) + 1:04d}", "kwantitatief", name, 1.3, clamp(b + rng.gauss(0, 0.1)), 90, 45, False, inh, sl, why,
                            f"kwantitatief/{name}/1", {"sjabloon": name}, seed, {"methode": "regelcheck", "resultaat": "antwoord berekend, geheel en positief"}))
    return out


# ---------------------------------------------------------------- v1.1: extra sjablonen (randen)
def _t_inhalen(rng):
    v1 = rng.choice([40, 50, 60, 72, 80])
    v2 = rng.choice([v for v in (60, 75, 90, 100, 120, 150) if v > v1])
    d = rng.choice([15, 20, 30, 45, 60])
    t = v1 * d / (v2 - v1)   # minuten na vertrek B
    if t != int(t) or t > 600:
        return None
    return (f"Auto A vertrekt aan {v1} km/u. {d} minuten later vertrekt auto B van dezelfde plek, dezelfde weg op, aan {v2} km/u. "
            f"Na hoeveel minuten rijden van auto B haalt B auto A in?", int(t), 1.5,
            f"A heeft {v1 * d / 60:g} km voorsprong; B wint {v2 - v1} km/u → {int(t)} min.", (v1, v2, d))


def _t_mengen(rng):
    x, y = rng.choice([1, 2, 3, 4]), rng.choice([1, 2, 3, 4])
    p1, p2 = rng.choice([5, 10, 20, 30, 40]), rng.choice([20, 50, 60, 80, 90])
    if p1 == p2:
        return None
    m = (x * p1 + y * p2) / (x + y)
    if m != int(m):
        return None
    return (f"Je mengt {x} liter siroop met {p1}% suiker met {y} liter siroop met {p2}% suiker. Hoeveel procent suiker heeft het mengsel?",
            int(m), 1.3, f"({x}·{p1} + {y}·{p2}) / {x + y} = {int(m)}%.", (x, p1, y, p2))


def _t_terugrekenen(rng):
    pct = rng.choice([10, 20, 25, 40, 50, 60, 75])
    orig = rng.choice([40, 60, 80, 100, 120, 160, 200, 240, 400])
    after = orig * (100 - pct) / 100
    if after != int(after):
        return None
    return (f"Na {pct}% korting kost een fiets nog € {int(after)}. Wat was de oorspronkelijke prijs in euro?", orig, 1.1,
            f"{int(after)} is {100 - pct}% van de oude prijs → {int(after)} / {(100 - pct) / 100:g} = {orig} (niet {int(after)} + {pct}%).", (pct, orig))


def _t_klas(rng):
    a, b = rng.choice([(2, 3), (3, 5), (4, 5), (3, 4), (5, 7), (2, 5)])
    k = rng.choice([2, 3, 4, 5, 6])
    return (f"In een groep is de verhouding jongens : meisjes = {a} : {b}. Er zijn {b * k} meisjes. Hoeveel personen telt de groep?",
            (a + b) * k, 0.4, f"{b * k} / {b} = {k} per deel; {a + b} delen = {(a + b) * k}.", (a, b, k))


def _t_wisselgeld(rng):
    n, p = rng.randint(2, 5), rng.choice([1, 2, 3, 4])
    betaal = rng.choice([v for v in (10, 20, 50) if v > n * p])
    return (f"Je koopt {n} broodjes van € {p} en betaalt met een briefje van € {betaal}. Hoeveel euro krijg je terug?", betaal - n * p, -2.0,
            f"{betaal} − {n}·{p} = {betaal - n * p}.", (n, p, betaal))


def _t_minuten(rng):
    h, m = rng.randint(1, 3), rng.choice([5, 10, 15, 20, 25, 30, 35, 40, 45, 50])
    return (f"Een film duurt {h} uur en {m} minuten. Hoeveel minuten is dat in totaal?", 60 * h + m, -1.7, f"{h}·60 + {m} = {60 * h + m}.", (h, m))


def _t_helft(rng):
    n = rng.choice([8, 12, 16, 20, 24, 40, 60, 80, 100])
    q = rng.choice([("de helft", 2), ("een kwart", 4)])
    if n % q[1]:
        return None
    return (f"Hoeveel is {q[0]} van {n}?", n // q[1], -2.3, f"{n} / {q[1]} = {n // q[1]}.", (n, q[1]))


EXTRA = {"inhalen": _t_inhalen, "mengen": _t_mengen, "terugrekenen": _t_terugrekenen, "klas_verhouding": _t_klas,
         "wisselgeld": _t_wisselgeld, "minuten": _t_minuten, "helft_kwart": _t_helft}


def kwantitatief_extra(seed: int, per_template: int = 25, prefix="G-KW2"):
    rng = random.Random(seed)
    out, seen = [], set()
    for name, fn in EXTRA.items():
        made, tries = 0, 0
        while made < per_template and tries < 800:
            tries += 1
            r = fn(rng)
            if not r:
                continue
            text, ans, b, why, key = r
            if (name, key) in seen or not (isinstance(ans, int) and 0 < ans < 100000):
                continue
            seen.add((name, key))
            made += 1
            inh, sl = open_(text, ans)
            out.append(item(f"{prefix}-{len(out) + 1:04d}", "kwantitatief", name, 1.3, clamp(b + rng.gauss(0, 0.1)), 120 if b > 1 else 60, 45, False,
                            inh, sl, why, f"kwantitatief/{name}/1", {"sjabloon": name}, seed,
                            {"methode": "regelcheck", "resultaat": "antwoord berekend, geheel en positief"}))
    return out
