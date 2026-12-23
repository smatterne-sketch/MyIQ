"""Werkgeheugen (cijferreeksen vooruit/achteruit, letter-cijfer sorteren) en
verwerkingssnelheid (symbool-cijfercodering).

Moeilijkheid (aanname, gebaseerd op de bekende spanwijdte bij volwassenen: ongeveer
7 ± 2 vooruit (Miller 1956), achteruit enkele elementen minder):
  vooruit   b = 0,5·(lengte − 7)
  achteruit b = 0,55·(lengte − 5)
  sorteren  b = 0,55·(lengte − 5) + 0,3
Snelheid: b = (symbolen per seconde − 0,55) / 0,15.

Regelcheck: geen herhaalde tekens naast elkaar, geen opeenvolgende reeksen (1-2-3),
antwoord berekend.
"""
from __future__ import annotations

import random
import string

from .common import clamp, item, open_

INSTR = {
    "vooruit": "Onthoud de cijfers en typ ze daarna in dezelfde volgorde.",
    "achteruit": "Onthoud de cijfers en typ ze daarna in OMGEKEERDE volgorde.",
    "sorteren": "Onthoud de tekens. Typ daarna eerst de cijfers van klein naar groot, dan de letters in alfabetische volgorde.",
}
LETTERS = [c for c in string.ascii_uppercase if c not in "IOQ"]


def _ok_digits(seq):
    for i in range(len(seq) - 1):
        if seq[i] == seq[i + 1] or abs(int(seq[i]) - int(seq[i + 1])) == 1 and i + 2 < len(seq) and int(seq[i + 2]) - int(seq[i + 1]) == int(seq[i + 1]) - int(seq[i]):
            return False
    return True


PLAN_V1 = [("vooruit", L, 25) for L in range(3, 10)] + [("achteruit", L, 25) for L in range(3, 9)] + [("sorteren", L, 20) for L in range(3, 8)]
# v1.1: randen (heel kort en heel lang)
PLAN_RAND = [("vooruit", 3, 15), ("vooruit", 4, 15), ("vooruit", 10, 20), ("achteruit", 3, 10), ("achteruit", 9, 20), ("sorteren", 8, 20)]


def werkgeheugen(seed: int, prefix="G-WG", plan=None):
    rng = random.Random(seed)
    out, seen = [], set()
    plan = plan or PLAN_V1
    for kind, L, n in plan:
        made, tries = 0, 0
        while made < n and tries < 2000:
            tries += 1
            if kind == "sorteren":
                nd = rng.randint(max(1, L // 2 - 1), L - 1)
                digits = rng.sample("123456789", nd)
                letters = rng.sample(LETTERS, L - nd)
                seq = digits + letters
                rng.shuffle(seq)
                if seq == sorted(seq):
                    continue
                ans = "".join(sorted(digits) + sorted(letters))
                b = 0.55 * (L - 5) + 0.3
            else:
                seq = [rng.choice("123456789") for _ in range(L)]
                if not _ok_digits(seq):
                    continue
                ans = "".join(seq if kind == "vooruit" else seq[::-1])
                b = 0.5 * (L - 7) if kind == "vooruit" else 0.55 * (L - 5)
            key = (kind, tuple(seq))
            if key in seen:
                continue
            seen.add(key)
            made += 1
            inh, sl = open_(INSTR[kind], ans, "tekst" if kind == "sorteren" else "getal",
                            presentatie={"reeks": seq, "ms_per_teken": 1000, "pauze_ms": 250})
            out.append(item(f"{prefix}-{len(out) + 1:04d}", "werkgeheugen", f"reeks_{kind}", 1.4, clamp(b + rng.gauss(0, 0.05)), 30, 20, False,
                            inh, sl, f"Reeks {' '.join(seq)} → {ans}.", f"werkgeheugen/{kind}/1", {"soort": kind, "lengte": L}, seed,
                            {"methode": "regelcheck", "resultaat": "antwoord berekend"}))
    return out


CODE = {"cirkel": "1", "driehoek": "2", "vierkant": "3", "ster": "4", "ruit": "5", "kruis": "6"}


def snelheid(seed: int, count: int = 300, prefix="G-SN", rate_filter=None, L_range=(4, 9), T_range=(8, 14)):
    rng = random.Random(seed)
    sym = list(CODE)
    out, seen = [], set()
    while len(out) < count:
        L = rng.randint(*L_range)
        T = rng.randint(*T_range)
        seq = [rng.choice(sym) for _ in range(L)]
        if any(seq[i] == seq[i + 1] for i in range(L - 1)) or tuple(seq) in seen:
            continue
        seen.add(tuple(seq))
        rate = L / T
        b = (rate - 0.55) / 0.15
        if not -2.8 <= b <= 2.8:
            continue
        if rate_filter and not rate_filter(b):
            continue
        ans = "".join(CODE[s] for s in seq)
        inh, sl = open_("Zet zo snel mogelijk elk symbool om naar zijn cijfer volgens de legende bovenaan.", ans, "getal",
                        figuur={"soort": "codering", "legende": [{"v": s, "cijfer": CODE[s]} for s in sym], "reeks": seq})
        out.append(item(f"{prefix}-{len(out) + 1:04d}", "snelheid", "symbool_codering", 1.3, clamp(b), T, T, False, inh, sl,
                        f"{L} symbolen in {T} s → {ans}.", "codering/1", {"symbolen": L, "seconden": T}, seed,
                        {"methode": "regelcheck", "resultaat": "antwoord berekend"}))
    return out
