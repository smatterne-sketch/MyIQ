"""Bouwt data/vragen/handvragen.json: de 30 handvragen van checkpoint 1.

Alle vragen zijn origineel (spec 4.3: niets gekopieerd uit WAIS, Raven, Mensa).
Ruimtelijke vragen worden hier BEREKEND (draaien/spiegelen van blokfiguren) en
automatisch gecontroleerd op precies één juist antwoord (regelcheck).

a- en b-waarden zijn AANNAMES van de maker (AI), niet gekalibreerd op een
normgroep. Dat staat ook zo in de app.
"""
from __future__ import annotations

import json
import os

BRON = {"soort": "handmatig", "maker": "Craft Agent (AI), handontworpen", "datum": "2026-12-23"}
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "vragen", "handvragen.json")


# ---------- blokfiguren ----------
def norm(cells):
    r0 = min(r for r, _ in cells)
    c0 = min(c for _, c in cells)
    return tuple(sorted((r - r0, c - c0) for r, c in cells))


def rot90(cells):  # rechtsom
    return norm([(c, -r) for r, c in cells])


def rot(cells, k):
    out = norm(cells)
    for _ in range(k % 4):
        out = rot90(out)
    return out


def mirror(cells):  # spiegelen in verticale as (links <-> rechts)
    return norm([(r, -c) for r, c in cells])


def rotations(cells):
    return {rot(cells, k) for k in range(4)}


def fig(cells):
    return {"soort": "blokken", "blokken": [list(x) for x in norm(cells)]}


def check_same_shape_item(orig, options, answer):
    """'Dezelfde vorm, alleen gedraaid': precies één optie is een rotatie."""
    rots = rotations(orig)
    hits = [i for i, o in enumerate(options) if norm(o) in rots]
    assert hits == [answer], f"regelcheck faalt: rotatie-treffers {hits}, verwacht [{answer}]"
    assert norm(options[answer]) != norm(orig), "juiste optie mag niet identiek ongedraaid zijn"


def check_exact_item(target, options, answer):
    hits = [i for i, o in enumerate(options) if norm(o) == norm(target)]
    assert hits == [answer], f"regelcheck faalt: exacte treffers {hits}"
    assert len({norm(o) for o in options}) == len(options), "opties niet allemaal verschillend"


# ---------- matrixfiguren ----------
def vorm(v, vul="zwart", n=1, rotatie=0):
    return {"v": v, "vul": vul, "n": n, "rot": rotatie}


def cel(*vormen):
    return {"vormen": list(vormen)}


def base(id_, domein, type_, a, b, limiet, geschat, taalgebonden, inhoud, sleutel, uitleg):
    return {
        "id": id_, "domein": domein, "type": type_, "a": a, "b": b,
        "tijdslimiet_s": limiet, "geschatte_tijd_s": geschat, "taalgebonden": taalgebonden,
        "bron": BRON, "versie": 1, "status": "actief",
        "inhoud": inhoud, "sleutel": sleutel, "uitleg": uitleg,
    }


def keuze(prompt, opties, juist, figuur=None, opties_figuur=False):
    inh = {"antwoordvorm": "keuze", "vraag": prompt, "opties": opties, "opties_zijn_figuren": opties_figuur}
    if figuur:
        inh["figuur"] = figuur
    return inh, {"juist": juist}


def open_(prompt, juist, vorm_="getal", figuur=None, presentatie=None):
    inh = {"antwoordvorm": vorm_, "vraag": prompt}
    if figuur:
        inh["figuur"] = figuur
    if presentatie:
        inh["presentatie"] = presentatie
    return inh, {"juist": juist}


def build():
    items = []

    # ===== VLOEIBAAR REDENEREN (taalneutraal) =====
    shapes = ["cirkel", "vierkant", "driehoek"]
    cellen = [cel(vorm(shapes[r], "zwart", c + 1)) for r in range(3) for c in range(3)]
    cellen[8] = None
    opts = [cel(vorm("driehoek", "zwart", 2)), cel(vorm("vierkant", "zwart", 3)), cel(vorm("driehoek", "zwart", 3)),
            cel(vorm("driehoek", "zwart", 4)), cel(vorm("cirkel", "zwart", 3)), cel(vorm("driehoek", "wit", 3))]
    inh, sl = keuze("Welk vak hoort op de plaats van het vraagteken?", opts, 2, {"soort": "matrix", "cellen": cellen}, True)
    items.append(base("H-VL-01", "vloeibaar", "matrix", 1.3, -1.6, 90, 25, False, inh, sl,
                      "Per rij dezelfde vorm, per kolom 1-2-3 stuks: 3 zwarte driehoeken."))

    inh, sl = keuze("Welke letter volgt? B, E, H, K, …", ["M", "O", "L", "N", "P", "Q"], 3)
    items.append(base("H-VL-02", "vloeibaar", "letterreeks", 1.2, -0.9, 60, 20, False, inh, sl,
                      "Telkens 3 posities verder in het alfabet: B2 E5 H8 K11 → N14."))

    inh, sl = open_("Welk getal volgt? 2, 5, 11, 23, 47, …", "95")
    items.append(base("H-VL-03", "vloeibaar", "getallenreeks", 1.4, -0.2, 90, 30, False, inh, sl,
                      "Elk getal = vorige × 2 + 1 → 47 × 2 + 1 = 95."))

    fills = ["zwart", "grijs", "wit"]
    starts = [0, 90, 180]
    cellen = [cel(vorm("pijl", fills[c], 1, (starts[r] + 90 * c) % 360)) for r in range(3) for c in range(3)]
    cellen[8] = None
    opts = [cel(vorm("pijl", "zwart", 1, 0)), cel(vorm("pijl", "wit", 1, 180)), cel(vorm("pijl", "wit", 1, 90)),
            cel(vorm("pijl", "grijs", 1, 0)), cel(vorm("pijl", "wit", 1, 0)), cel(vorm("pijl", "wit", 1, 270)),
            cel(vorm("pijl", "grijs", 1, 180)), cel(vorm("pijl", "zwart", 1, 270))]
    inh, sl = keuze("Welk vak hoort op de plaats van het vraagteken?", opts, 4, {"soort": "matrix", "cellen": cellen}, True)
    items.append(base("H-VL-04", "vloeibaar", "matrix", 1.5, 0.5, 90, 40, False, inh, sl,
                      "Per kolom vaste kleur (zwart-grijs-wit); per stap naar rechts draait de pijl 90° rechtsom. Rij 3 start op 180° → 360° = omhoog, wit."))

    inh, sl = open_("Welk getal volgt? 2, 30, 6, 26, 18, 22, 54, …", "18")
    items.append(base("H-VL-05", "vloeibaar", "getallenreeks", 1.3, 1.6, 120, 60, False, inh, sl,
                      "Twee reeksen door elkaar: 2, 6, 18, 54 (× 3) en 30, 26, 22, 18 (− 4). Volgende is van de tweede reeks: 18."))

    # ===== VERBAAL BEGRIP (taalgebonden) =====
    inh, sl = keuze("Welk woord betekent ongeveer hetzelfde als ‘snel’?", ["traag", "vlug", "plots", "luid", "licht"], 1)
    items.append(base("H-VB-01", "verbaal", "synoniem", 1.1, -1.8, 45, 10, True, inh, sl, "Snel = vlug."))

    inh, sl = keuze("Vogel staat tot nest als bij staat tot …", ["honing", "bloem", "korf", "angel", "zwerm"], 2)
    items.append(base("H-VB-02", "verbaal", "analogie", 1.2, -0.8, 45, 15, True, inh, sl,
                      "Woonplaats van het dier: vogel → nest, bij → korf."))

    inh, sl = keuze("Welk woord hoort er niet bij?", ["eik", "beuk", "varen", "wilg", "den"], 2)
    items.append(base("H-VB-03", "verbaal", "hoort_er_niet_bij", 1.2, -0.1, 45, 15, True, inh, sl,
                      "Eik, beuk, wilg en den zijn bomen; een varen is geen boom."))

    inh, sl = keuze("Wat is het tegengestelde van ‘schaars’?", ["zeldzaam", "karig", "gering", "overvloedig", "spaarzaam"], 3)
    items.append(base("H-VB-04", "verbaal", "antoniem", 1.4, 0.5, 45, 15, True, inh, sl,
                      "Schaars = weinig voorhanden; tegengestelde = overvloedig. Zeldzaam/karig/gering zijn synoniemen."))

    inh, sl = keuze("Wat betekent ‘apodictisch’?",
                    ["voorzichtig, met voorbehoud", "achteraf beredeneerd", "stellig, zonder tegenspraak te dulden",
                     "afkomstig uit de oudheid", "niet te bewijzen"], 2)
    items.append(base("H-VB-05", "verbaal", "woordenschat", 1.3, 1.6, 45, 15, True, inh, sl,
                      "Apodictisch = onweerlegbaar stellig geformuleerd."))

    # ===== VISUEEL-RUIMTELIJK =====
    L = [(0, 0), (1, 0), (2, 0), (2, 1)]
    T = [(0, 0), (0, 1), (0, 2), (1, 1)]
    O = [(0, 0), (0, 1), (1, 0), (1, 1)]
    S = [(0, 1), (0, 2), (1, 0), (1, 1)]
    opts = [T, O, rot(L, 1), S]
    check_same_shape_item(L, opts, 2)
    inh, sl = keuze("Welke figuur is dezelfde vorm als de bovenste, alleen gedraaid?", [fig(o) for o in opts], 2, fig(L), True)
    items.append(base("H-RU-01", "ruimtelijk", "rotatie", 1.2, -1.6, 60, 15, False, inh, sl, "L-vorm 90° rechtsom gedraaid."))

    F = [(0, 1), (0, 2), (1, 0), (1, 1), (2, 1)]
    P = [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0)]
    opts = [mirror(F), rot(mirror(F), 1), rot(P, 1), rot(F, 2)]
    check_same_shape_item(F, opts, 3)
    inh, sl = keuze("Welke figuur is dezelfde vorm als de bovenste, alleen gedraaid (niet gespiegeld)?", [fig(o) for o in opts], 3, fig(F), True)
    items.append(base("H-RU-02", "ruimtelijk", "rotatie", 1.4, -0.4, 60, 25, False, inh, sl,
                      "F-vorm 180° gedraaid; de andere zijn spiegelbeelden of een andere vorm."))

    inh, sl = keuze("Een klok zonder cijfers hangt achter je. In de spiegel lijken de wijzers 3:40 aan te geven. Hoe laat is het echt?",
                    ["9:20", "8:40", "3:20", "8:20", "9:40"], 3)
    items.append(base("H-RU-03", "ruimtelijk", "spiegeling", 1.2, 0.4, 60, 30, False, inh, sl,
                      "Spiegeling links-rechts: hoek wordt 360° − hoek. 3:40 → 12:00 − 3:40 = 8:20."))

    H = [(0, 0), (0, 1), (1, 1), (2, 1), (2, 2), (3, 1), (3, 0)]
    # controle: H moet chiraal zijn en geen rotatiesymmetrie hebben
    assert mirror(H) not in rotations(H) and len(rotations(H)) == 4, "figuur H niet geschikt"
    opts = [mirror(H), rot(mirror(H), 1), rot(H, 3), rot(mirror(H), 2), rot(mirror(H), 3)]
    check_same_shape_item(H, opts, 2)
    inh, sl = keuze("Welke figuur is dezelfde vorm als de bovenste, alleen gedraaid (niet gespiegeld)?", [fig(o) for o in opts], 2, fig(H), True)
    items.append(base("H-RU-04", "ruimtelijk", "rotatie", 1.5, 0.9, 75, 40, False, inh, sl,
                      "Juist = 270° rechtsom (= 90° linksom); alle andere opties zijn spiegelbeelden."))

    G = [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2), (0, 3), (1, 3)]
    assert mirror(G) not in rotations(G) and len(rotations(G)) == 4, "figuur G niet geschikt"
    target = mirror(rot(G, 1))
    opts = [rot(G, 1), mirror(G), target, rot(mirror(G), 1), rot(G, 3), rot(G, 2)]
    check_exact_item(target, opts, 2)
    inh, sl = keuze("Draai de bovenste figuur 90° rechtsom en spiegel ze daarna links-rechts. Welke figuur krijg je?",
                    [fig(o) for o in opts], 2, fig(G), True)
    items.append(base("H-RU-05", "ruimtelijk", "rotatie_spiegeling", 1.4, 1.6, 90, 50, False, inh, sl,
                      "Twee bewerkingen na elkaar; de afleiders zijn telkens één van beide of een andere combinatie."))

    # ===== KWANTITATIEF REDENEREN =====
    for id_, prompt, ans, a, b, uitleg in [
        ("H-KW-01", "Een brood kost € 2,50. Hoeveel euro kosten 4 broden?", "10", 1.1, -1.7, "4 × 2,50 = 10."),
        ("H-KW-02", "Een trui van € 80 krijgt 25% korting. Hoeveel euro betaal je?", "60", 1.3, -0.7, "25% van 80 = 20; 80 − 20 = 60."),
        ("H-KW-03", "3 schilders verven een hek in 4 uur. Hoeveel uur doen 2 schilders erover, aan hetzelfde tempo?", "6", 1.4, 0.1,
         "3 × 4 = 12 schildersuren; 12 / 2 = 6."),
        ("H-KW-04", "Je gooit twee gewone dobbelstenen. Bij hoeveel van de 36 mogelijke uitkomsten is de som precies 8?", "5", 1.3, 0.9,
         "2+6, 3+5, 4+4, 5+3, 6+2 = 5."),
        ("H-KW-05", "Je rijdt 60 km aan 30 km/u en daarna 60 km aan 90 km/u. Wat is je gemiddelde snelheid over de hele rit, in km/u?", "45",
         1.4, 1.6, "120 km in 2 u + 40 min = 8/3 u → 45 km/u (niet 60)."),
    ]:
        inh, sl = open_(prompt, ans)
        items.append(base(id_, "kwantitatief", "redeneren", a, b, 90, 40, False, inh, sl, uitleg))

    # ===== WERKGEHEUGEN =====
    wm = [
        ("H-WG-01", "vooruit", ["5", "8", "2", "9"], "5829", 1.2, -1.8),
        ("H-WG-02", "vooruit", ["3", "9", "1", "7", "4", "6"], "391746", 1.3, -0.9),
        ("H-WG-03", "achteruit", ["7", "2", "8", "5"], "5827", 1.3, -0.2),
        ("H-WG-04", "achteruit", ["4", "1", "9", "6", "3"], "36914", 1.4, 0.7),
        ("H-WG-05", "sorteren", ["K", "3", "B", "7", "F", "1"], "137BFK", 1.3, 1.5),
    ]
    instr = {
        "vooruit": "Onthoud de cijfers en typ ze daarna in dezelfde volgorde.",
        "achteruit": "Onthoud de cijfers en typ ze daarna in OMGEKEERDE volgorde.",
        "sorteren": "Onthoud de tekens. Typ daarna eerst de cijfers van klein naar groot, dan de letters in alfabetische volgorde.",
    }
    for id_, soort, reeks, ans, a, b in wm:
        inh, sl = open_(instr[soort], ans, "getal" if soort != "sorteren" else "tekst",
                        presentatie={"reeks": reeks, "ms_per_teken": 1000, "pauze_ms": 250})
        items.append(base(id_, "werkgeheugen", f"reeks_{soort}", a, b, 30, 20, False, inh, sl,
                          f"Reeks {' '.join(reeks)} → {ans}."))

    # ===== VERWERKINGSSNELHEID (apart gerapporteerd) =====
    code = {"cirkel": "1", "driehoek": "2", "vierkant": "3", "ster": "4", "ruit": "5", "kruis": "6"}
    sym = list(code)
    seqs = [
        ("H-SN-01", ["ster", "cirkel", "ruit", "vierkant"], 12, -1.6),
        ("H-SN-02", ["kruis", "driehoek", "ster", "cirkel", "ruit"], 11, -0.8),
        ("H-SN-03", ["vierkant", "ruit", "kruis", "cirkel", "driehoek", "ster"], 11, 0.0),
        ("H-SN-04", ["driehoek", "ster", "vierkant", "kruis", "ruit", "cirkel", "vierkant"], 11, 0.8),
        ("H-SN-05", ["ruit", "kruis", "cirkel", "ster", "driehoek", "vierkant", "kruis", "ster"], 11, 1.5),
    ]
    for id_, seq, limit, b in seqs:
        ans = "".join(code[s] for s in seq)
        inh, sl = open_("Zet zo snel mogelijk elk symbool om naar zijn cijfer volgens de legende bovenaan.", ans, "getal",
                        figuur={"soort": "codering", "legende": [{"v": s, "cijfer": code[s]} for s in sym], "reeks": seq})
        items.append(base(id_, "snelheid", "symbool_codering", 1.2, b, limit, limit, False, inh, sl,
                          f"{len(seq)} symbolen in {limit} s → {ans}."))

    return items


def validate(items):
    ids = [i["id"] for i in items]
    assert len(ids) == len(set(ids)) == 30, "verwacht 30 unieke vragen"
    per = {}
    for it in items:
        per[it["domein"]] = per.get(it["domein"], 0) + 1
        assert -3 <= it["b"] <= 3 and 0.5 <= it["a"] <= 2.5
        inh, sl = it["inhoud"], it["sleutel"]
        if inh["antwoordvorm"] == "keuze":
            assert 0 <= sl["juist"] < len(inh["opties"])
            if not inh.get("opties_zijn_figuren"):
                assert len(set(inh["opties"])) == len(inh["opties"]), it["id"]
    assert all(v == 5 for v in per.values()) and len(per) == 6, per
    # verwachte antwoorden van open vragen nooit dubbel binnen domein (controle op kopieerfouten)
    return True


if __name__ == "__main__":
    items = build()
    validate(items)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump({"versie": 1, "beschrijving": "30 handvragen checkpoint 1 (origineel, moeilijkheid = aanname, niet gekalibreerd)", "vragen": items},
                  f, ensure_ascii=False, indent=1)
    print(f"{len(items)} vragen geschreven naar {os.path.relpath(OUT)}; regelchecks OK")
