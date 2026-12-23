"""Visueel-ruimtelijk: blokfiguren draaien/spiegelen en spiegelklokken.

Regelcheck: alle opties worden berekend (draaien/spiegelen van coördinaten). Bij
'herkennen' moet precies één optie een rotatie van de figuur zijn; bij 'samengesteld'
moet precies één optie exact gelijk zijn aan het resultaat. Figuren hebben geen
rotatie- of spiegelsymmetrie, zodat alle 8 oriëntaties verschillen.

Moeilijkheid (aanname; Shepard & Metzler, mentale rotatie: meer blokken en
spiegel-afleiders maken het moeilijker):
  herkennen: −1,9 + 0,25·(blokken − 4) + 0,35·(spiegel-afleiders) + 0,2 als 90°/270°
  samengesteld (draaien + spiegelen): 0,7 + 0,2·(blokken − 5)
  spiegelklok: −0,9 (heel uur) … +0,6 (minuten niet op 0/30)
"""
from __future__ import annotations

import random

from .common import clamp, fig_blokken, item, keuze, mirror, norm, orientations, rot, rotations

NEIGH = [(0, 1), (1, 0), (0, -1), (-1, 0)]


def random_polyomino(rng: random.Random, n: int):
    cells = {(0, 0)}
    while len(cells) < n:
        r, c = rng.choice(sorted(cells))
        dr, dc = rng.choice(NEIGH)
        cells.add((r + dr, c + dc))
    return norm(cells)


def asymmetric(cells) -> bool:
    return len(orientations(cells)) == 8


def _fits(cells, maxdim=4):
    r = max(x for x, _ in cells) + 1
    c = max(y for _, y in cells) + 1
    return max(r, c) <= maxdim


def herkennen(seed: int, count: int, prefix="G-RU-RH"):
    rng = random.Random(seed)
    out, seen = [], set()
    tries = 0
    while len(out) < count and tries < count * 100:
        tries += 1
        n = rng.choice([4, 5, 5, 6, 6, 7, 8])
        shape = random_polyomino(rng, n)
        if not asymmetric(shape) or not _fits(shape):
            continue
        canon = min(orientations(shape))
        if canon in seen:
            continue
        k = rng.choice([1, 2, 3])
        correct = rot(shape, k)
        n_opts = rng.choice([4, 5, 6])
        n_mirror = rng.randint(1, n_opts - 1) if n >= 5 else rng.randint(0, 2)
        mirrors = rng.sample(sorted(rotations(mirror(shape))), min(n_mirror, 4))
        others = []
        while len(mirrors) + len(others) < n_opts - 1:
            o = random_polyomino(rng, n)
            if o not in orientations(shape) and _fits(o) and all(o not in orientations(x) for x in others):
                others.append(rot(o, rng.randint(0, 3)))
        opts = [correct] + mirrors + others
        rng.shuffle(opts)
        hits = [i for i, o in enumerate(opts) if o in rotations(shape)]
        if len(hits) != 1 or len({tuple(o) for o in opts}) != len(opts):
            continue
        seen.add(canon)
        b = -1.9 + 0.25 * (n - 4) + 0.35 * len(mirrors) + (0.2 if k in (1, 3) else 0.0)
        inh, sl = keuze("Welke figuur is dezelfde vorm als de bovenste, alleen gedraaid (niet gespiegeld)?",
                        [fig_blokken(o) for o in opts], hits[0], fig_blokken(shape), True)
        out.append(item(f"{prefix}-{len(out) + 1:04d}", "ruimtelijk", "rotatie", 1.3, clamp(b + rng.gauss(0, 0.1)), 75, 35, False, inh, sl,
                        f"Juist: {90 * k}° rechtsom gedraaid; {len(mirrors)} spiegelbeeld(en) als afleider.", "rotatie_herkennen/1",
                        {"blokken": n, "draaiing": 90 * k, "spiegel_afleiders": len(mirrors), "opties": n_opts}, seed,
                        {"methode": "regelcheck", "resultaat": "precies één rotatie"}))
    return out


def samengesteld(seed: int, count: int, prefix="G-RU-SG"):
    rng = random.Random(seed)
    out, seen = [], set()
    tries = 0
    while len(out) < count and tries < count * 100:
        tries += 1
        n = rng.choice([5, 6, 7])
        shape = random_polyomino(rng, n)
        if not asymmetric(shape) or not _fits(shape):
            continue
        canon = min(orientations(shape))
        if canon in seen:
            continue
        k = rng.choice([1, 2, 3])
        target = mirror(rot(shape, k))
        others = sorted(orientations(shape) - {target})
        dis = rng.sample(others, 5)
        opts = [target] + dis
        rng.shuffle(opts)
        if [i for i, o in enumerate(opts) if o == target].__len__() != 1:
            continue
        seen.add(canon)
        richting = {1: "90° rechtsom", 2: "180°", 3: "90° linksom"}[k]
        b = 0.7 + 0.2 * (n - 5) + (0.2 if k != 2 else 0.0)
        inh, sl = keuze(f"Draai de bovenste figuur {richting} en spiegel ze daarna links-rechts. Welke figuur krijg je?",
                        [fig_blokken(o) for o in opts], opts.index(target), fig_blokken(shape), True)
        out.append(item(f"{prefix}-{len(out) + 1:04d}", "ruimtelijk", "rotatie_spiegeling", 1.3, clamp(b + rng.gauss(0, 0.1)), 90, 50, False, inh, sl,
                        f"Eerst {richting} draaien, dan links-rechts spiegelen.", "samengesteld/1", {"blokken": n, "draaiing": richting}, seed,
                        {"methode": "regelcheck", "resultaat": "precies één exacte match"}))
    return out


def _fmt(h, m):
    return f"{h}:{m:02d}"


def spiegelklok(seed: int, count: int, prefix="G-RU-SK"):
    rng = random.Random(seed)
    out, seen = [], set()
    combos = [(h, m) for h in range(1, 13) for m in range(0, 60, 5)]
    rng.shuffle(combos)
    for h, m in combos:
        if len(out) >= count:
            break
        if (h, m) in seen:
            continue
        tot = (12 * 60 - (h % 12) * 60 - m) % (12 * 60)
        rh, rm = divmod(tot, 60)
        rh = rh or 12
        if (rh, rm) == (h, m):
            continue  # 6:00 en 12:00 zijn hun eigen spiegelbeeld
        seen.add((h, m))
        correct = _fmt(rh, rm)
        cands = {_fmt(h, m), _fmt((12 - h) % 12 or 12, m), _fmt(rh, (60 - rm) % 60 if rm else 30), _fmt(rh % 12 + 1, rm), _fmt((rh - 2) % 12 + 1, rm)}
        cands.discard(correct)
        cands = sorted(cands)
        if len(cands) < 4:
            continue
        dis = rng.sample(cands, 4)
        opts = [correct] + dis
        rng.shuffle(opts)
        b = -0.9 if m == 0 else (-0.2 if m == 30 else 0.6)
        inh, sl = keuze(f"Een klok zonder cijfers hangt achter je. In de spiegel lijken de wijzers {_fmt(h, m)} aan te geven. Hoe laat is het echt?",
                        opts, opts.index(correct))
        out.append(item(f"{prefix}-{len(out) + 1:04d}", "ruimtelijk", "spiegeling", 1.2, clamp(b + rng.gauss(0, 0.1)), 60, 30, False, inh, sl,
                        f"Spiegeling links-rechts: 12:00 − {_fmt(h, m)} = {correct}.", "spiegelklok/1", {"getoond": _fmt(h, m)}, seed,
                        {"methode": "regelcheck", "resultaat": "berekend"}))
    return out


OPS = {"r90": ("draai 90° rechtsom", lambda c: rot(c, 1)), "r180": ("draai 180°", lambda c: rot(c, 2)),
       "lr": ("spiegel links-rechts", mirror), "bo": ("spiegel boven-onder", lambda c: rot(mirror(c), 2))}


def drie_bewerkingen(seed: int, count: int, prefix="G-RU-DB"):
    """Drie bewerkingen na elkaar (b ≈ 1,6–2,1). Regelcheck: precies één exacte match."""
    rng = random.Random(seed)
    out, seen = [], set()
    tries = 0
    while len(out) < count and tries < count * 100:
        tries += 1
        n = rng.choice([6, 7, 8])
        shape = random_polyomino(rng, n)
        if not asymmetric(shape) or not _fits(shape):
            continue
        canon = min(orientations(shape))
        if canon in seen:
            continue
        keys = [rng.choice(list(OPS)) for _ in range(3)]
        if len(set(keys)) < 2:
            continue
        target = shape
        for k in keys:
            target = OPS[k][1](target)
        target = norm(target)
        dis = rng.sample(sorted(orientations(shape) - {target}), 5)
        opts = [target] + dis
        rng.shuffle(opts)
        seen.add(canon)
        b = 1.6 + 0.15 * (n - 6) + (0.2 if target == norm(shape) else 0.0)
        stappen = ", dan ".join(OPS[k][0] for k in keys)
        inh, sl = keuze(f"Pas op de bovenste figuur na elkaar toe: {stappen}. Welke figuur krijg je?",
                        [fig_blokken(o) for o in opts], opts.index(target), fig_blokken(shape), True)
        out.append(item(f"{prefix}-{len(out) + 1:04d}", "ruimtelijk", "drie_bewerkingen", 1.3, clamp(b + rng.gauss(0, 0.1)), 120, 70, False, inh, sl,
                        f"Bewerkingen: {stappen}.", "drie_bewerkingen/1", {"blokken": n, "bewerkingen": keys}, seed,
                        {"methode": "regelcheck", "resultaat": "precies één exacte match"}))
    return out


def identiek(seed: int, count: int, prefix="G-RU-ID"):
    """Makkelijk (v1.1): 'Welke figuur is precies dezelfde?' Afleiders = andere figuren met evenveel
    blokjes (geen draaiing ervan), soms één spiegelbeeld (iets moeilijker).
    b = −2,3 + 0,1·(blokken − 5) + 0,5 bij spiegel-afleider. Regelcheck: precies één exacte match."""
    rng = random.Random(seed)
    out, seen = [], set()
    tries = 0
    while len(out) < count and tries < count * 100:
        tries += 1
        n = rng.choice([5, 6, 7, 8])
        shape = random_polyomino(rng, n)
        if not asymmetric(shape) or not _fits(shape):
            continue
        canon = min(orientations(shape))
        if canon in seen:
            continue
        with_mirror = rng.random() < 0.4
        dis = [mirror(shape)] if with_mirror else []
        guard = 0
        while len(dis) < 4 and guard < 200:
            guard += 1
            o = random_polyomino(rng, n)
            if _fits(o) and o not in orientations(shape) and all(o not in orientations(x) for x in dis):
                dis.append(o)
        if len(dis) < 4:
            continue
        opts = [shape] + dis
        rng.shuffle(opts)
        if [i for i, o in enumerate(opts) if o == shape].__len__() != 1:
            continue
        seen.add(canon)
        b = -2.3 + 0.1 * (n - 5) + (0.5 if with_mirror else 0.0)
        inh, sl = keuze("Welke figuur is precies dezelfde als de bovenste (niet gedraaid, niet gespiegeld)?",
                        [fig_blokken(o) for o in opts], opts.index(shape), fig_blokken(shape), True)
        out.append(item(f"{prefix}-{len(out) + 1:04d}", "ruimtelijk", "identiek", 1.1, clamp(b + rng.gauss(0, 0.1)), 45, 15, False, inh, sl,
                        "Precies dezelfde figuur; de andere zijn andere vormen" + (" of een spiegelbeeld." if with_mirror else "."), "identiek/1",
                        {"blokken": n, "spiegel_afleider": with_mirror}, seed, {"methode": "regelcheck", "resultaat": "precies één exacte match"}))
    return out
