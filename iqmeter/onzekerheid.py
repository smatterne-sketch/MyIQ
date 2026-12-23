"""Onzekerheid over de vraagparameters zolang er geen kalibratiedata is.

Aanpak (docs/kalibratie-onzekerheid.md) splitst de fout in twee delen:

1. WILLEKEURIGE fout per vraag (de ene vraag te zwaar geschat, de andere te licht).
   Wordt meegenomen via verwachte responsfuncties (ERF; Mislevy, Wingersky &
   Sheehan, 1994): de kanscurve wordt gemiddeld over de onzekerheid van a en b.
   Dat verbreedt het interval automatisch en dempt het kapitaliseren op
   overschatte discriminatie bij adaptieve selectie (van der Linden & Glas, 2000).
   Deze fout middelt uit over vragen en weken.

2. SYSTEMATISCHE fout (alle vragen samen te makkelijk/moeilijk geschat).
   Verschuift het hele niveau, middelt NIET uit, maar valt weg in een trend en
   in vergelijkingen tussen jouw eigen weken. Daarom apart: het niveau-interval
   = meetfout + normeringsonzekerheid LEVEL_SD; trend en weekvergelijking
   gebruiken alleen de meetfout.

De groottes zijn AANNAMES op basis van literatuur over het voorspellen van
vraagmoeilijkheid zonder testdata: correlaties tussen voorspelde en echte
moeilijkheid liggen meestal tussen 0,3 en 0,8 (experts, tekstmodellen, LLM's).
Bij r = 0,7 en een spreiding van b van ±1 SD is de restfout sqrt(1 - 0,49) = 0,71.
"""
from __future__ import annotations

import json

# (sd_b, sd_loga) per bron
PER_BRON = {
    "handmatig": (0.70, 0.30),   # door maker/AI geschat, r ≈ 0,7 met echte moeilijkheid
    "ai": (0.70, 0.30),
    "generator": (0.50, 0.25),   # regelgebaseerde moeilijkheid (LLTM-achtig), r ≈ 0,85 (aanname, te toetsen)
    "gekalibreerd": (0.0, 0.0),  # na kalibratie op echte data: eigen standaardfouten gebruiken
    "test": (0.0, 0.0),
}
DEFAULT = (0.70, 0.30)

# Systematische onzekerheid over het absolute niveau (in theta). 0,33 θ ≈ 5 IQ-punten (1 SD).
LEVEL_SD = 0.33

ENABLED = True   # schakelaar voor simulaties/vergelijking


def voor_bron(bron) -> tuple[float, float]:
    if not ENABLED:
        return 0.0, 0.0
    if isinstance(bron, str):
        try:
            bron = json.loads(bron)
        except (ValueError, TypeError):
            bron = {}
    soort = (bron or {}).get("soort", "")
    return PER_BRON.get(soort, DEFAULT)


def level_sd() -> float:
    return LEVEL_SD if ENABLED else 0.0
