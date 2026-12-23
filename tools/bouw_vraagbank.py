"""Bouwt vraagbank v1 (checkpoint 3) uit de generatoren en schrijft data/vragen/gen-*.json.

Deterministisch: zelfde seeds = zelfde vragen en ids. Na uitrol NOOIT de inhoud van
een bestaande id wijzigen (de gezien-lijst verwijst ernaar); nieuwe vragen = nieuwe
seed/prefix of hogere versie.

Gebruik: python3 tools/bouw_vraagbank.py
"""
from __future__ import annotations

import collections
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

from iqmeter.bank import Question, load_items, validate_question  # noqa: E402
from iqmeter.generatoren.geheugen_snelheid import PLAN_RAND, snelheid, werkgeheugen  # noqa: E402
from iqmeter.generatoren.kwantitatief import kwantitatief, kwantitatief_extra  # noqa: E402
from iqmeter.generatoren.matrices import matrices  # noqa: E402
from iqmeter.generatoren.reeksen import letter_series, number_series, number_series_hard  # noqa: E402
from iqmeter.generatoren.ruimtelijk import drie_bewerkingen, herkennen, identiek, samengesteld, spiegelklok  # noqa: E402
from iqmeter.generatoren.verbaal import verbaal, verbaal2  # noqa: E402

OUT = os.path.join(ROOT, "data", "vragen")


def inhoudssleutel(q):
    """Wat telt als 'dezelfde vraag' (ook met andere opties of id)."""
    t, inh = q["type"], q["inhoud"]
    if inh.get("figuur", {}) and inh["figuur"].get("soort") == "blokken":
        from iqmeter.generatoren.common import norm, orientations
        cells = norm([tuple(c) for c in inh["figuur"]["blokken"]])
        return ("blokken", t, min(orientations(cells)))
    if inh.get("figuur", {}) and inh["figuur"].get("soort") == "matrix":
        return ("matrix", json.dumps(inh["figuur"], sort_keys=True))
    if inh.get("presentatie"):
        return ("reeks", t, tuple(inh["presentatie"]["reeks"]))
    if inh.get("figuur", {}) and inh["figuur"].get("soort") == "codering":
        return ("codering", tuple(inh["figuur"]["reeks"]))
    if q["domein"] == "verbaal":   # zelfde vraagtekst ('hoort er niet bij'), andere woorden = andere vraag
        return ("tekst", inh.get("vraag"), tuple(sorted(map(str, inh.get("opties", [])))))
    return ("tekst", inh.get("vraag"))


def rand(items, prefix, lo=None, hi=None, bestaand=()):
    """Alleen randvragen (b <= lo of b >= hi) die inhoudelijk nog niet bestaan; nieuwe ids met eigen prefix."""
    seen = set(bestaand)
    out = []
    for q in items:
        if not ((lo is not None and q["b"] <= lo) or (hi is not None and q["b"] >= hi)):
            continue
        k = inhoudssleutel(q)
        if k in seen:
            continue
        seen.add(k)
        q = dict(q)
        q["id"] = f"{prefix}-{len(out) + 1:04d}"
        out.append(q)
    return out

BESTANDEN = {
    "gen-vloeibaar.json": lambda: number_series(101, 150) + letter_series(102, 80) + matrices(201, 150) + number_series_hard(103, 80),
    "gen-ruimtelijk.json": lambda: herkennen(301, 200) + samengesteld(302, 100) + spiegelklok(303, 100) + drie_bewerkingen(304, 80),
    "gen-kwantitatief.json": lambda: kwantitatief(401),
    "gen-werkgeheugen.json": lambda: werkgeheugen(501),
    "gen-snelheid.json": lambda: snelheid(601, 300),
    "gen-verbaal.json": lambda: verbaal(701),
}

# v1.1: randvragen (heel makkelijk / heel moeilijk) en een tweede verbale woordenlijst.
# Elke functie krijgt de inhoudssleutels van alles wat al bestaat (geen inhoudelijke herhaling).
BESTANDEN_V11 = {
    "gen-v11-vloeibaar.json": lambda k: (rand(number_series(111, 500), "G-VL-R1", lo=-1.6, hi=1.3, bestaand=k)
                                         + rand(matrices(211, 900), "G-VL-R2", lo=-1.4, hi=0.9, bestaand=k)
                                         + rand(number_series_hard(113, 200), "G-VL-R3", hi=1.3, bestaand=k)),
    "gen-v11-ruimtelijk.json": lambda k: (rand(herkennen(311, 400), "G-RU-R1", lo=-1.2, bestaand=k)
                                          + rand(drie_bewerkingen(314, 200), "G-RU-R2", hi=1.4, bestaand=k)
                                          + rand(samengesteld(312, 200), "G-RU-R3", hi=1.1, bestaand=k)
                                          + rand(identiek(315, 160), "G-RU-R4", lo=99, bestaand=k)),
    "gen-v11-kwantitatief.json": lambda k: rand(kwantitatief_extra(411), "G-KW2", lo=99, bestaand=k),
    "gen-v11-werkgeheugen.json": lambda k: rand(werkgeheugen(511, prefix="T", plan=PLAN_RAND), "G-WG2", lo=99, bestaand=k),
    "gen-v11-snelheid.json": lambda k: rand(snelheid(611, 160, prefix="T", rate_filter=lambda b: b <= -1.3 or b >= 1.5, L_range=(3, 10), T_range=(8, 18)),
                                            "G-SN2", lo=99, bestaand=k),
    "gen-v11-verbaal.json": lambda k: verbaal2(702),
}


def check_stabiel(pad, items, force=False):
    """Bestaande ids mogen niet van inhoud veranderen (gezien-lijst!). Nieuwe ids mogen erbij."""
    if not os.path.exists(pad) or force:
        return
    with open(pad, encoding="utf-8") as f:
        oud = {q["id"]: q for q in json.load(f)["vragen"]}
    for q in items:
        o = oud.get(q["id"])
        if o and (o["inhoud"], o["sleutel"]) != (q["inhoud"], q["sleutel"]):
            raise SystemExit(f"STOP: inhoud van bestaande vraag {q['id']} zou veranderen. Gebruik een nieuwe seed/prefix, "
                             f"of --force als de bank nog nergens in gebruik is.")
    weg = set(oud) - {q["id"] for q in items}
    if weg:
        raise SystemExit(f"STOP: {len(weg)} bestaande vragen zouden verdwijnen (bv. {sorted(weg)[:3]}). Zet ze liever op 'afgekeurd'.")


def main():
    force = "--force" in sys.argv
    totaal = collections.Counter()
    per_b = collections.defaultdict(collections.Counter)
    alle_ids = set()
    hand = [q.raw for q in load_items(os.path.join(OUT, "handvragen.json"))]
    keys = {inhoudssleutel(q) for q in hand}
    eerste_id = {inhoudssleutel(q): q["id"] for q in hand}
    for naam, fn in list(BESTANDEN.items()) + list(BESTANDEN_V11.items()):
        items = fn(keys) if naam in BESTANDEN_V11 else fn()
        # inhoudelijke dubbels (ook over bestanden heen) nooit tonen: status 'afgekeurd', id blijft bestaan
        eerste = dict(eerste_id)
        for q in items:
            k = inhoudssleutel(q)
            if k in keys or k in eerste:
                q["status"] = "afgekeurd"
                q["bron"]["dubbel_van"] = eerste.get(k, "eerdere vraag")
            else:
                eerste[k] = q["id"]
            keys.add(k)
        eerste_id = eerste
        for q in items:
            errs = validate_question(q)
            if errs:
                raise SystemExit(f"{q['id']}: {errs}")
            if q["id"] in alle_ids:
                raise SystemExit(f"dubbele id {q['id']}")
            alle_ids.add(q["id"])
            Question(q).params  # noqa: B018 (controle: parameters bruikbaar)
            totaal[q["domein"]] += 1
            per_b[q["domein"]][max(-3, min(3, round(q["b"])))] += 1
        check_stabiel(os.path.join(OUT, naam), items, force)
        with open(os.path.join(OUT, naam), "w", encoding="utf-8") as f:
            json.dump({"versie": 1, "beschrijving": f"Vraagbank v1, gegenereerd ({naam}); moeilijkheid = aanname uit generatorparameters",
                       "vragen": items}, f, ensure_ascii=False, separators=(",", ":"))
        print(f"{naam}: {len(items)} vragen")
    print("\nPer domein:", dict(totaal), "totaal", sum(totaal.values()))
    print("Spreiding b (afgerond):")
    for d, c in per_b.items():
        print(f"  {d:13s}", " ".join(f"{k:+d}:{c[k]}" for k in range(-3, 4)))


if __name__ == "__main__":
    main()
