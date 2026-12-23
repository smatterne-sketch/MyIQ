"""Verbaal begrip: synoniemen, antoniemen, 'hoort er niet bij' en analogieën uit lexicon_nl.

Validatie: woordenlijst door AI opgesteld; elke gegenereerde vraag wordt daarna door een
tweede, onafhankelijke AI-beoordeling gecontroleerd op precies één verdedigbaar antwoord
(tools/valideer_verbaal.py). Afgekeurde vragen komen niet in de bank.
Moeilijkheid: niveau van het doelwoord (lexicon_nl.NIVEAU_B), aanname.
"""
from __future__ import annotations

import json
import os
import random

from .common import clamp, item, keuze
from . import lexicon_nl, lexicon_nl_2


def _related(word, lex=lexicon_nl):
    rel = {word}
    for a, b, _ in lex.SYNONIEMEN + lex.ANTONIEMEN:
        if word in (a, b):
            rel |= {a, b}
    return rel


def _word_pool(lex=lexicon_nl):
    pool = {}
    for a, b, lvl in lex.SYNONIEMEN + lex.ANTONIEMEN:
        for w in (a, b):
            pool.setdefault(w, lvl)
    return pool


def _pick_distractors(rng, pool, avoid, lvl, k):
    cands = [w for w, l in pool.items() if abs(l - lvl) <= 1 and w not in avoid]
    if len(cands) < k:
        cands = [w for w in pool if w not in avoid]
    return rng.sample(sorted(cands), k)


BRONNEN = os.path.join(os.path.dirname(__file__), "..", "..", "data", "bronnen")


def _load(name):
    path = os.path.join(BRONNEN, name)
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def verbaal2(seed: int, met_validatie=True):
    """Tweede woordenlijst (v1.1), eigen afleiders- en validatiebestanden."""
    return verbaal(seed, "G-VB2", met_validatie, lex=lexicon_nl_2, afl_file="verbaal2_afleiders.json", val_file="verbaal2_validatie.json")


def verbaal(seed: int, prefix="G-VB", met_validatie=True, lex=lexicon_nl, afl_file="verbaal_afleiders.json", val_file="verbaal_validatie.json"):
    """Alle verbale vragen. Met met_validatie=True worden vragen die de tweede AI afkeurde weggelaten
    en krijgen de overige het validatieresultaat in hun bron."""
    SYNONIEMEN, ANTONIEMEN, CATEGORIEEN, RELATIES, NIVEAU_B = lex.SYNONIEMEN, lex.ANTONIEMEN, lex.CATEGORIEEN, lex.RELATIES, lex.NIVEAU_B
    rng = random.Random(seed)
    pool = _word_pool(lex)
    afleiders = _load(afl_file).get("afleiders", {})
    validatie = _load(val_file) if met_validatie else {}
    out = []

    counter = [0]

    def add(type_, b, inh, sl, uitleg, params):
        counter[0] += 1
        id_ = f"{prefix}-{counter[0]:04d}"   # id staat vast, ook als een vraag afgekeurd wordt
        bb = clamp(b + rng.gauss(0, 0.1))
        v = validatie.get(id_)
        if met_validatie:
            if not v or not v.get("ok"):
                return   # niet gevalideerd of afgekeurd: niet in de bank
        out.append(item(id_, "verbaal", type_, 1.3, bb, 45, 15, True, inh, sl, uitleg, f"verbaal/{type_}/1", params, seed,
                        {"methode": "tweede AI (onafhankelijke beoordeling)", "resultaat": "eenduidig", "opmerking": v.get("opmerking", "")} if v else None))

    for i, (w, syn, lvl) in enumerate(SYNONIEMEN):
        avoid = _related(w, lex) | _related(syn, lex)
        dis = [x for x in afleiders.get(f"S{i}", []) if x not in avoid][:4]
        if len(dis) < 4:
            dis += _pick_distractors(rng, pool, avoid | set(dis), lvl, 4 - len(dis))
        opts = [syn] + dis
        rng.shuffle(opts)
        inh, sl = keuze(f"Welk woord betekent ongeveer hetzelfde als ‘{w}’?", opts, opts.index(syn))
        add("synoniem", NIVEAU_B[lvl], inh, sl, f"{w} = {syn}.", {"woord": w, "niveau": lvl})

    for i, (w, ant, lvl) in enumerate(ANTONIEMEN):
        avoid = {w, ant}
        syns = []
        dis = [x for x in afleiders.get(f"A{i}", []) if x not in avoid][:4]
        if len(dis) < 4:
            dis += _pick_distractors(rng, pool, avoid | set(dis), lvl, 4 - len(dis))
        opts = [ant] + dis
        rng.shuffle(opts)
        inh, sl = keuze(f"Wat is het tegengestelde van ‘{w}’?", opts, opts.index(ant))
        add("antoniem", NIVEAU_B[lvl] + (0.2 if syns else 0.0), inh, sl, f"Tegengestelde van {w} = {ant}.", {"woord": w, "niveau": lvl})

    cats = sorted(CATEGORIEEN)
    used_intruders = set()
    for cat in cats:
        members, lvl = CATEGORIEEN[cat]
        mem = members[:]
        rng.shuffle(mem)
        for k in range(3):
            four = mem[(k * 4) % len(mem):(k * 4) % len(mem) + 4]
            if len(four) < 4:
                four = (mem + mem)[k * 4: k * 4 + 4]
            others = [c for c in cats if c != cat]
            rng.shuffle(others)
            intruder = None
            for oc in others:
                cand = [m for m in CATEGORIEEN[oc][0] if m not in used_intruders and m not in members]
                if cand:
                    intruder = rng.choice(cand)
                    break
            used_intruders.add(intruder)
            opts = four + [intruder]
            rng.shuffle(opts)
            inh, sl = keuze("Welk woord hoort er niet bij?", opts, opts.index(intruder))
            add("hoort_er_niet_bij", NIVEAU_B[lvl] - 0.1, inh, sl, f"De andere zijn {cat}; {intruder} niet.", {"categorie": cat, "niveau": lvl})

    for rel, (desc, pairs, lvl) in RELATIES.items():
        n = len(pairs)
        for i in range(n):
            a, b_ = pairs[i]
            c, d = pairs[(i + 1) % n]
            others = [p[1] for j, p in enumerate(pairs) if p[1] not in (b_, d)]
            dis = rng.sample(others, min(4, len(others)))
            # één afleider uit een andere relatie die met c te maken kan hebben
            other_rel = [p[1] for r2, (_, ps, _) in RELATIES.items() if r2 != rel for p in ps if p[0] == c and p[1] != d]
            dis = (other_rel[:1] + [x for x in dis if x not in other_rel[:1]])[:4]
            if len(dis) < 4:
                continue
            opts = [d] + dis
            rng.shuffle(opts)
            inh, sl = keuze(f"{a.capitalize()} staat tot {b_} als {c} staat tot …", opts, opts.index(d))
            add("analogie", NIVEAU_B[lvl] + 0.2, inh, sl, f"Relatie: {desc}. {c} → {d}.", {"relatie": rel, "niveau": lvl})
    return out
