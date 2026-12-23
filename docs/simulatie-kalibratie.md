# Simulatie: ongekalibreerde vraagmoeilijkheid

Zie docs/kalibratie-onzekerheid.md voor aanpak en bronnen. Script: sim/kalibratie.py (300 runs per cel voor 1 sessie; 60 personen × 8 weken).
Simulatieruis: bij 300 runs ±1,3 procentpunt (1 SE), bij 60 personen ±2,8 procentpunt. Doel: dekking ±95%.

Cel = dekking meetinterval / dekking niveau-interval / gem. meetmarge (IQ). Systematische verschuiving waar ~ N(0; 0,33).

| scenario (1 sessie, 36 vragen) | θ −2 | −1 | 0 | +1 | +2 | max bias | slechtste dekking |
|---|---|---|---|---|---|---|---|
| Oud: geen ERF, ware fout b 0,7 / log a 0,3 | 87% / 92% / ±7.4 | 91% / 95% / ±7.0 | 92% / 94% / ±6.7 | 92% / 93% / ±6.8 | 86% / 94% / ±7.3 | 0.14 | 86% |
| ERF 0,7/0,3, ware fout 0,7/0,3 (juist ingeschat) | 94% / 96% / ±9.3 | 94% / 95% / ±8.8 | 95% / 95% / ±8.6 | 96% / 97% / ±8.6 | 93% / 93% / ±9.1 | 0.07 | 93% |
| ERF 0,7/0,3, ware fout 0,5/0,2 (te voorzichtig) | 96% / 96% / ±9.3 | 97% / 97% / ±8.8 | 97% / 96% / ±8.5 | 98% / 98% / ±8.6 | 96% / 97% / ±9.1 | 0.05 | 96% |
| ERF 0,7/0,3, ware fout 0,9/0,4 (onderschat) | 92% / 95% / ±9.3 | 92% / 95% / ±8.8 | 93% / 95% / ±8.5 | 91% / 95% / ±8.6 | 90% / 93% / ±9.1 | 0.15 | 90% |
| Generator: ERF 0,5/0,25, ware fout 0,5/0,25 | 94% / 96% / ±8.5 | 95% / 96% / ±8.0 | 96% / 97% / ±7.7 | 95% / 95% / ±7.8 | 97% / 96% / ±8.3 | 0.07 | 94% |

| scenario (gemiddelde na 8 weken) | θ −2 | −1 | 0 | +1 | +2 | max bias | slechtste dekking |
|---|---|---|---|---|---|---|---|
| Oud: geen ERF, ware fout b 0,7 / log a 0,3 | 88% / 97% / ±3.3 | 87% / 97% / ±3.2 | 90% / 93% / ±3.2 | 95% / 98% / ±3.2 | 83% / 95% / ±3.4 | 0.11 | 83% |
| ERF 0,7/0,3, ware fout 0,7/0,3 (juist ingeschat) | 98% / 98% / ±3.9 | 92% / 98% / ±3.8 | 90% / 97% / ±3.8 | 97% / 93% / ±3.8 | 93% / 95% / ±4.1 | 0.03 | 90% |
| ERF 0,7/0,3, ware fout 0,9/0,4 (onderschat) | 92% / 95% / ±3.9 | 90% / 97% / ±3.8 | 93% / 93% / ±3.8 | 95% / 97% / ±3.8 | 88% / 95% / ±4.0 | 0.10 | 88% |
| ERF 0,7/0,3, ware fout 0,9/0,4 (onderschat, herhaling met andere seed) | 93% / 95% / ±4.0 | 93% / 97% / ±3.8 | 93% / 95% / ±3.8 | 93% / 90% / ±3.8 | 90% / 92% / ±4.0 | 0.07 | 90% |

**Lezing.** Zonder ERF (oude aanpak) zakt de dekking van het meetinterval tot 83–86% aan de uitersten. Met ERF en juist ingeschatte onzekerheid: 93–97% (1 sessie) en 90–98% (8 weken, binnen simulatieruis). Het niveau-interval (incl. normeringsonzekerheid ±5 punten) dekt 93–98%. Is de echte fout groter dan aangenomen (0,9 i.p.v. 0,7), dan 88–93%: de aannames zijn de zwakke plek, niet het model.
