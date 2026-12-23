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

from iqmeter.bank import Question, validate_question  # noqa: E402
from iqmeter.generatoren.geheugen_snelheid import snelheid, werkgeheugen  # noqa: E402
from iqmeter.generatoren.kwantitatief import kwantitatief  # noqa: E402
from iqmeter.generatoren.matrices import matrices  # noqa: E402
from iqmeter.generatoren.reeksen import letter_series, number_series, number_series_hard  # noqa: E402
from iqmeter.generatoren.ruimtelijk import drie_bewerkingen, herkennen, samengesteld, spiegelklok  # noqa: E402
from iqmeter.generatoren.verbaal import verbaal  # noqa: E402

OUT = os.path.join(ROOT, "data", "vragen")

BESTANDEN = {
    "gen-vloeibaar.json": lambda: number_series(101, 150) + letter_series(102, 80) + matrices(201, 150) + number_series_hard(103, 80),
    "gen-ruimtelijk.json": lambda: herkennen(301, 200) + samengesteld(302, 100) + spiegelklok(303, 100) + drie_bewerkingen(304, 80),
    "gen-kwantitatief.json": lambda: kwantitatief(401),
    "gen-werkgeheugen.json": lambda: werkgeheugen(501),
    "gen-snelheid.json": lambda: snelheid(601, 300),
    "gen-verbaal.json": lambda: verbaal(701),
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
    for naam, fn in BESTANDEN.items():
        items = fn()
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
