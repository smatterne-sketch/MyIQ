# Checkpoint 2 — simulatie-validatie meetmodel

Seed 2026, 500 virtuele testpersonen per θ (scenario A–C), 100 personen × 8 weken (D). Rekentijd 346.1 s.
Eis (spec 9): schatting gemiddeld binnen ±0,2 θ van de waarheid én 95%-interval dekt de waarheid in ±95% van de simulaties.
Getoetst als: |bias| ≤ 0,20 en dekking tussen 93% en 97% bij elke θ.
Configuratie: 2PL met vaste gokkans c = 1/opties, EAP met prior N(0; 1.5²), vaste sessielengte, inloop-SD {1: 0.26, 2: 0.2, 3: 0.13}, drift 0.15/jaar.

### A. Modelconform, synthetische bank 600 vragen, 1 sessie, vaste lengte 36

| θ waar | bias θ | RMSE θ | dekking 95% | gem. SE | gem. IQ-interval (±) | gem. vragen |
|---|---|---|---|---|---|---|
| -2.0 | +0.067 | 0.244 | 93.6% | 0.241 | ±7.1 | 36.0 |
| -1.0 | +0.005 | 0.222 | 96.0% | 0.225 | ±6.6 | 36.0 |
| +0.0 | -0.004 | 0.227 | 95.6% | 0.234 | ±6.9 | 36.0 |
| +1.0 | -0.023 | 0.243 | 94.4% | 0.238 | ±7.0 | 36.0 |
| +2.0 | -0.050 | 0.247 | 94.6% | 0.247 | ±7.3 | 36.0 |

Bias-eis: **GESLAAGD** · Dekkingseis: **GESLAAGD**
Stopredenen: {'doellengte': 2500}

Per domein (één sessie):

| domein | dekking 95% | gem. SE | IQ-interval (±) |
|---|---|---|---|
| vloeibaar | 95.8% | 0.565 | ±16.6 |
| verbaal | 97.6% | 0.720 | ±21.2 |
| ruimtelijk | 97.2% | 0.711 | ±20.9 |
| kwantitatief | 96.0% | 0.507 | ±14.9 |
| werkgeheugen | 97.0% | 0.503 | ±14.8 |
| snelheid | 95.8% | 0.522 | ±15.4 |

### A24. Idem, korte sessie (vaste lengte 24, ±15 min)

| θ waar | bias θ | RMSE θ | dekking 95% | gem. SE | gem. IQ-interval (±) | gem. vragen |
|---|---|---|---|---|---|---|
| -2.0 | +0.076 | 0.297 | 94.6% | 0.300 | ±8.8 | 24.0 |
| -1.0 | +0.018 | 0.285 | 93.2% | 0.273 | ±8.0 | 24.0 |
| +0.0 | +0.032 | 0.268 | 95.6% | 0.281 | ±8.3 | 24.0 |
| +1.0 | -0.029 | 0.289 | 94.6% | 0.289 | ±8.5 | 24.0 |
| +2.0 | -0.054 | 0.311 | 95.2% | 0.305 | ±9.0 | 24.0 |

Bias-eis: **GESLAAGD** · Dekkingseis: **GESLAAGD**
Stopredenen: {'doellengte': 2500}

Per domein (één sessie):

| domein | dekking 95% | gem. SE | IQ-interval (±) |
|---|---|---|---|
| vloeibaar | 96.6% | 0.676 | ±19.9 |
| verbaal | 97.8% | 0.849 | ±25.0 |
| ruimtelijk | 98.1% | 0.839 | ±24.7 |
| kwantitatief | 97.3% | 0.616 | ±18.1 |
| werkgeheugen | 95.3% | 0.623 | ±18.3 |
| snelheid | 96.3% | 0.639 | ±18.8 |

### B. Huidige prototypebank: 30 handvragen (5 per domein), 1 sessie

| θ waar | bias θ | RMSE θ | dekking 95% | gem. SE | gem. IQ-interval (±) | gem. vragen |
|---|---|---|---|---|---|---|
| -2.0 | +0.140 | 0.498 | 94.4% | 0.553 | ±16.3 | 30.0 |
| -1.0 | +0.007 | 0.465 | 95.6% | 0.463 | ±13.6 | 30.0 |
| +0.0 | -0.016 | 0.393 | 97.4% | 0.409 | ±12.0 | 30.0 |
| +1.0 | -0.079 | 0.401 | 95.8% | 0.415 | ±12.2 | 30.0 |
| +2.0 | -0.088 | 0.482 | 95.6% | 0.493 | ±14.5 | 30.0 |

Bias-eis: **GESLAAGD** · Dekkingseis: **NIET GEHAALD**
Stopredenen: {'bank_uitgeput': 2500}

Per domein (één sessie):

| domein | dekking 95% | gem. SE | IQ-interval (±) |
|---|---|---|---|
| vloeibaar | 95.6% | 0.839 | ±24.7 |
| verbaal | 95.6% | 0.955 | ±28.1 |
| ruimtelijk | 96.4% | 0.955 | ±28.1 |
| kwantitatief | 95.3% | 0.799 | ±23.5 |
| werkgeheugen | 94.5% | 0.797 | ±23.4 |
| snelheid | 94.6% | 0.824 | ±24.2 |

### C. Moeilijkheid/discriminatie fout geschat (b ± 0,5 SD, a × e^N(0;0,25)), 600-bank

| θ waar | bias θ | RMSE θ | dekking 95% | gem. SE | gem. IQ-interval (±) | gem. vragen |
|---|---|---|---|---|---|---|
| -2.0 | +0.078 | 0.281 | 89.8% | 0.240 | ±7.1 | 36.0 |
| -1.0 | +0.026 | 0.250 | 93.4% | 0.224 | ±6.6 | 36.0 |
| +0.0 | -0.027 | 0.266 | 92.0% | 0.234 | ±6.9 | 36.0 |
| +1.0 | -0.061 | 0.272 | 90.2% | 0.238 | ±7.0 | 36.0 |
| +2.0 | -0.083 | 0.313 | 89.0% | 0.249 | ±7.3 | 36.0 |

Bias-eis: **GESLAAGD** · Dekkingseis: **NIET GEHAALD**
Stopredenen: {'doellengte': 2500}

Per domein (één sessie):

| domein | dekking 95% | gem. SE | IQ-interval (±) |
|---|---|---|---|
| vloeibaar | 94.9% | 0.565 | ±16.6 |
| verbaal | 96.6% | 0.719 | ±21.1 |
| ruimtelijk | 97.2% | 0.709 | ±20.8 |
| kwantitatief | 94.4% | 0.509 | ±15.0 |
| werkgeheugen | 95.5% | 0.507 | ±14.9 |
| snelheid | 92.2% | 0.521 | ±15.3 |

### D. Wekelijks gemiddelde, 8 sessies, met oefeneffect (+0,13 / +0,26 SD), waarheid = geoefend niveau

| θ waar | bias na 3 | dekking na 3 | ± IQ na 3 | bias na 8 | dekking na 8 | ± IQ na 8 | gem. SE per sessie |
|---|---|---|---|---|---|---|---|
| -2.0 | -0.123 | 95.0% | ±5.7 | -0.068 | 93.0% | ±3.8 | 0.343 |
| -1.0 | -0.134 | 95.0% | ±5.7 | -0.031 | 96.0% | ±3.6 | 0.321 |
| +0.0 | -0.118 | 97.0% | ±5.6 | -0.070 | 95.0% | ±3.6 | 0.321 |
| +1.0 | -0.154 | 96.0% | ±5.7 | -0.060 | 95.0% | ±3.7 | 0.324 |
| +2.0 | -0.172 | 92.0% | ±5.7 | -0.064 | 96.0% | ±4.0 | 0.361 |

Ter vergelijking, naïef gemiddelde (1/SE²-gewichten op de sessieschattingen, zonder prior-correctie en zonder inloopweging), na 8 sessies:

θ -2: bias -0.027, dekking 94% · θ -1: bias -0.038, dekking 95% · θ +0: bias -0.098, dekking 87% · θ +1: bias -0.131, dekking 76% · θ +2: bias -0.189, dekking 62%

Vals-positieve trend (ware score constant, sessie 4–8): 5.0% (verwacht ±5%).

### D0. Wekelijks gemiddelde, 8 sessies, zonder oefeneffect

| θ waar | bias na 3 | dekking na 3 | ± IQ na 3 | bias na 8 | dekking na 8 | ± IQ na 8 | gem. SE per sessie |
|---|---|---|---|---|---|---|---|
| -2.0 | +0.039 | 100.0% | ±5.7 | +0.000 | 98.0% | ±4.0 | 0.364 |
| -1.0 | +0.018 | 98.0% | ±5.7 | +0.020 | 94.0% | ±3.6 | 0.321 |
| +0.0 | -0.009 | 98.0% | ±5.7 | -0.023 | 98.0% | ±3.7 | 0.324 |
| +1.0 | -0.047 | 98.0% | ±5.7 | -0.034 | 90.0% | ±3.7 | 0.325 |
| +2.0 | -0.042 | 98.0% | ±5.7 | -0.015 | 96.0% | ±3.8 | 0.346 |

Ter vergelijking, naïef gemiddelde (1/SE²-gewichten op de sessieschattingen, zonder prior-correctie en zonder inloopweging), na 8 sessies:

θ -2: bias +0.086, dekking 84% · θ -1: bias +0.048, dekking 92% · θ +0: bias -0.021, dekking 98% · θ +1: bias -0.068, dekking 86% · θ +2: bias -0.093, dekking 84%

Vals-positieve trend (ware score constant, sessie 4–8): 3.6% (verwacht ±5%).

### E. Extremen (regel 8.10)

| θ waar | gem. schatting | max |schatting| | gem. intervalbreedte IQ | vlag alles goed/fout |
|---|---|---|---|---|
| -3.5 | -3.33 | 3.77 | 17.1 | 0% |
| +3.5 | +3.35 | 3.78 | 16.5 | 2% |

### F. Populatie θ ~ N(0,1), 1 sessie, 600-bank

bias +0.009 · RMSE 0.227 · dekking 96.2% · correlatie waar/geschat 0.976 · gem. SE 0.234 · gem. vragen 36.0
