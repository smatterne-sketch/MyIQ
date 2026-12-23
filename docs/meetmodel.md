# MyIQ — meetmodel en ontwerpbeslissingen

Stand: 23 december 2026, na checkpoint 1 (prototype) en checkpoint 2 (simulatie).
Elke afwijking van de specificatie staat hier met de reden en de cijfers.

## 1. Model (spec 5.1)
- P(juist | θ) = c + (1 − c) / (1 + e^(−a(θ − b))). a en b per vraag; **c vast** = 1/aantal opties bij meerkeuze, 0 bij open antwoord. Geen D = 1,7.
- IQ = 100 + 15θ. 95%-interval = θ ± 1,96·SE.
- Schatting: EAP op een rooster −4…+4 (stap 0,05). Blijft eindig bij alles-goed/alles-fout (regel 8.10).

## 2. Afwijkingen van de spec (op basis van checkpoint 2)
| Spec | Gekozen | Waarom |
|---|---|---|
| Prior N(0,1) | **N(0; 1,5²)** (nog steeds zwak, eindig) | Met N(0,1) bias ±0,10–0,12 en dekking 93% aan de uitersten; met 1,5 bias ≤0,07 en dekking ≥94%. Zie `docs/simulatie-varianten.md`. |
| Stop bij 36 vragen óf SE ≤ 0,30 (min. 24) | **Vaste lengte** (standaard 36; 24/48 instelbaar), geen vroege stop | Vroege stop op SE gaf dekking 89–92% bij θ = ±2, ongeacht de prior: stoppen op het moment dat de SE toevallig laag is maakt die SE te optimistisch. Vaste lengte = ook beter vergelijkbaar. |
| Demo-gemiddelde "±113–114" | 114 (95%: 109–119) | Klopt met de spec. (Met N(0,1) en prior-correctie werd het 115; met de gekozen prior 114.) |

## 3. Sessieflow (spec 5.2)
- **Rondes**: elke ronde 1 vraag per domein in vaste volgorde (vloeibaar, verbaal, ruimtelijk, kwantitatief, werkgeheugen, snelheid). Stopregel enkel op rondegrenzen → elk domein even vaak. Pauze mogelijk na elke ronde (geen timer).
- Vraagkeuze: maximale Fisher-informatie bij huidige θ, enkel ongeziene actieve vragen.
- Startpunt selectie = vorig gewogen gemiddelde (prior N(start, 1) enkel voor de keuze). De **gerapporteerde** schatting gebruikt altijd de vaste prior, zodat sessies onafhankelijk blijven.
- Timeout = fout, apart geregistreerd. Server meet de tijd (marge 5 s); werkgeheugen krijgt 3 s aftellen + presentatietijd extra.
- Instructie + oefenvoorbeeld (telt niet) bij het eerste werkgeheugen- en snelheidsitem; getoond vóór de vraag geserveerd wordt.
- Geen terugknop: server aanvaardt enkel een antwoord op de openstaande vraag.
- Herladen tijdens een vraag: zelfde vraag met resterende tijd; bij werkgeheugen telt een onderbreking na de presentatie als tijd op (anders zou je de reeks twee keer zien).

## 4. Verwerkingssnelheid
Gemeten in elke sessie (symbool-cijfercodering, tijdsdruk, open antwoord), maar **niet in het totaal** (`SPEED_IN_TOTAL = False` in `iqmeter/engine.py`) en apart gerapporteerd. Spec: "snelheid is geen intelligentie". Eén schakelaar als je het anders wil.

## 5. Van sessies naar gemiddelde (spec 5.3)
1. Per sessie wordt de prior er (normaal-benadering) weer uitgehaald en één keer op het geheel toegepast. Zonder die correctie stapelt de krimp naar 100 zich op: in simulatie D zakt de dekking van het naïeve gemiddelde na 8 weken tot 62% bij θ = +2, met correctie 96%.
2. Gewicht w = 1/SE_eff² met SE_eff² = SE_lik² + inloop² + drift.
3. **Inloopfase**: extra SD 0,26 / 0,20 / 0,13 voor weeksessie 1/2/3. Er wordt **niets afgetrokken** (dat zou de score stiekem bijstellen). Gevolg, eerlijk in de UI: na de inloop meet MyIQ je *geoefende* niveau; een eerste afname ligt gemiddeld ±4 punten lager.
4. **Recenter weegt zwaarder** (doel 3): random-walk-drift 0,15 θ per jaar als extra variantie voor oudere sessies.
5. **Trend**: gewogen regressie θ op weken, vanaf 4 sessies, enkel "stijgend/dalend" als |helling| > 1,96·SE; anders "stabiel binnen de meetfout". Vals-positief in simulatie: 3,6–5,0%.
6. Domeinprofiel: zelfde weging per domein. Verschil domein vs. totaal is "betekenisvol" als |Δ| > 1,96·√(SE_d² + SE_tot²).

## 6. Kernregels: waar afgedwongen
| Regel | Waar |
|---|---|
| Nooit dezelfde vraag 2× | `seen_question` PRIMARY KEY (profiel, vraag); kandidaten vooraf gefilterd; ook oefen- en afgebroken sessies tellen als gezien. Test met geforceerde kleine bank. |
| Nooit score zonder interval | `score_block()` levert altijd iq+onder+boven; UI toont enkel via `fmtScore`/`scoreHtml`; audit-test op broncode én gerenderde DOM. |
| Geen "officieel IQ" | Audit-test (broncode + UI-test). Enkel ontkennend gebruikt ("geen officiële IQ-test"). |
| Oefensessies tellen niet | Alleen `type='week'` in het gemiddelde. |
| Context beïnvloedt score niet | Test: zelfde antwoorden, andere context → identieke score. |
| Afgekeurde vraag | Sessies met die vraag worden gemarkeerd en herberekend zonder die vraag. |

## 7. Antwoorden na afloop (spec 6.4, open vraag 2)
Enkel juist/fout per vraag; juiste antwoorden van bankvragen worden niet getoond. De client krijgt de sleutel nooit (ook niet tijdens de sessie). Bij procedurele vragen (checkpoint 3) kan uitleg wel.

## 8. Bekende beperkingen (eerlijk)
- a/b-waarden zijn aannames (AI). Opgelost met verwachte responsfuncties + apart niveau-interval: zie `docs/kalibratie-onzekerheid.md` en `docs/simulatie-kalibratie.md`.
- 30 handvragen = precies één sessie van 30 vragen (5 rondes) per profiel. Interval ±12–16 IQ-punten (scenario B).
- Domeinscores per sessie hebben ±15–21 punten marge bij 6 vragen per domein; de ±9–11 uit de demo-data (spec 14) zijn pas haalbaar na meerdere weken (gecombineerd domeinprofiel).
