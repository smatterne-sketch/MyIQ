"""Gedeelde hulpfuncties voor de vraaggeneratoren (checkpoint 3).

Elke generator levert vragen in hetzelfde formaat als de handvragen, met
bron = {"soort": "generator", "generator": naam, "parameters": {...}, "seed": ...}.
Moeilijkheid b en discriminatie a volgen uit de generatorparameters via een
gedocumenteerde regel (docs/vraagbank-v1.md). Het zijn aannames, niet gekalibreerd.

BELANGRIJK: de uitvoer moet deterministisch zijn (vaste seed). Een eenmaal
uitgerolde vraag-id mag nooit van inhoud veranderen (de gezien-lijst verwijst ernaar).
Wijzig je een generator, gebruik dan een nieuwe versie/prefix.
"""
from __future__ import annotations

import random

DATUM = "2026-12-23"


def clamp(x: float, lo: float = -2.9, hi: float = 2.9) -> float:
    return max(lo, min(hi, x))


def item(id_, domein, type_, a, b, limiet, geschat, taalgebonden, inhoud, sleutel, uitleg, generator, params, seed, validatie=None):
    bron = {"soort": "generator", "generator": generator, "parameters": params, "seed": seed, "datum": DATUM}
    if validatie:
        bron["validatie"] = validatie
    return {
        "id": id_, "domein": domein, "type": type_, "a": round(a, 2), "b": round(clamp(b), 2),
        "tijdslimiet_s": limiet, "geschatte_tijd_s": geschat, "taalgebonden": taalgebonden,
        "bron": bron, "versie": 1, "status": "actief",
        "inhoud": inhoud, "sleutel": sleutel, "uitleg": uitleg,
    }


def keuze(prompt, opties, juist, figuur=None, opties_figuur=False):
    inh = {"antwoordvorm": "keuze", "vraag": prompt, "opties": opties, "opties_zijn_figuren": opties_figuur}
    if figuur:
        inh["figuur"] = figuur
    return inh, {"juist": juist}


def open_(prompt, juist, vorm="getal", figuur=None, presentatie=None):
    inh = {"antwoordvorm": vorm, "vraag": prompt}
    if figuur:
        inh["figuur"] = figuur
    if presentatie:
        inh["presentatie"] = presentatie
    return inh, {"juist": str(juist)}


def shuffle_options(rng: random.Random, correct, distractors):
    opts = [correct] + list(distractors)
    rng.shuffle(opts)
    return opts, opts.index(correct)


# ---------- blokfiguren (polyomino's) ----------
def norm(cells):
    r0 = min(r for r, _ in cells)
    c0 = min(c for _, c in cells)
    return tuple(sorted((r - r0, c - c0) for r, c in cells))


def rot90(cells):
    return norm([(c, -r) for r, c in cells])


def rot(cells, k):
    out = norm(cells)
    for _ in range(k % 4):
        out = rot90(out)
    return out


def mirror(cells):
    return norm([(r, -c) for r, c in cells])


def rotations(cells):
    return {rot(cells, k) for k in range(4)}


def orientations(cells):
    return rotations(cells) | rotations(mirror(cells))


def fig_blokken(cells):
    return {"soort": "blokken", "blokken": [list(x) for x in norm(cells)]}
