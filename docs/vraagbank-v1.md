# Checkpoint 3 — vraagbank v1

Stand 23 december 2026. Eis spec 9: ≥ 600 gevalideerde vragen of generatoren die dat equivalent
leveren, verdeeld over domeinen en moeilijkheid.

## Resultaat
**2262 vragen** (30 handgemaakt + 2232 gegenereerd), alle automatisch gecontroleerd.

| Domein | Vragen | Generatoren | Controle |
|---|---|---|---|
| Vloeibaar | 465 | getallenreeksen (9 regeltypes + 2 moeilijke), letterreeksen, 3×3-matrices | oplosser met 10 regelfamilies: alle passende regels moeten hetzelfde antwoord geven; matrices per kenmerk idem |
| Ruimtelijk | 437 | blokfiguren draaien (herkennen), draaien+spiegelen, drie bewerkingen, spiegelklok | alle opties berekend; precies één juiste (geen symmetrische figuren) |
| Kwantitatief | 332 | 14 sjablonen (procenten, verhoudingen, werk, gemiddelde snelheid, kansen, …) | antwoord berekend, geheel en positief; inhoudelijk gelijke vragen (zelfde snelheden/kranen) gelden als dezelfde |
| Werkgeheugen | 430 | cijfers vooruit (3–9), achteruit (3–8), letter-cijfer sorteren (3–7) | antwoord berekend; geen herhaalde of opeenvolgende cijfers |
| Snelheid | 305 | symbool-cijfercodering, 4–9 symbolen in 8–14 s | antwoord berekend |
| Verbaal | 293 | synoniemen, antoniemen, hoort-er-niet-bij, analogieën uit een AI-opgestelde woordenlijst | afleiders door AI 1 (zelfde woordsoort, plausibel); **blinde controle door AI 2**: kiest zelf het antwoord en beoordeelt eenduidigheid. 298 → 288 goedgekeurd, 0 afwijkende antwoorden. Afgekeurd o.a. ‘pertinent’ (Vlaams = relevant), smid → hamer/aambeeld |

Moeilijkheid: regels per generator (in de broncode bovenaan elk bestand), gebaseerd op
regelcomplexiteit (aantal regels, regeltype, aantal blokken, spanlengte, woordniveau). Dit
blijven aannames; daarom rekent de app met onzekerheid ±0,5 (generator) en ±0,7 (handmatig/AI).

Spreiding b (afgerond) per domein: elk domein heeft vragen van ongeveer −2 tot +2.

## Spelregels voor de bank
- `python3 tools/bouw_vraagbank.py` is deterministisch (vaste seeds).
- Het script **weigert** te bouwen als een bestaande vraag-id van inhoud zou veranderen of
  zou verdwijnen (de gezien-lijst verwijst ernaar). Nieuwe vragen = nieuwe seed/prefix.
  Foute vraag = in de app op ‘afgekeurd’ zetten (sessies worden herberekend).
- Na afloop krijgt de gebruiker bij **gegenereerde** vragen het juiste antwoord en uitleg
  (uniek, komt nooit terug); bij handvragen alleen juist/fout.

## Simulatie met de echte bank (`docs/simulatie-vraagbank-v1.md`)
Ware parameters = aangenomen + fout volgens de onzekerheidsaannames + systematische verschuiving.

- **Eén sessie:** bias ≤ 0,09 θ; dekking meetmarge 92,5–95,5%, niveau-interval 94–96,5%
  (200 runs per θ: simulatieruis ±1,5 procentpunt). Meetmarge ±9,5–10,6 IQ-punten per sessie.
- **Een jaar lang wekelijks:** de bank volstaat tot **week 49** (verbaal raakt eerst op).
  De precisie per sessie **daalt** naarmate de beste vragen gebruikt zijn: rond θ = 0 van ±9,5
  naar ±11; aan de randen (θ = −1 en +2) van ±10 naar ±15–18 tegen het einde van het jaar.

## Wat dit betekent en wat de volgende stap is
1. Voor het eerste half jaar is de bank ruim voldoende.
2. Voor een volledig jaar en goede precisie aan de randen: **vraagbank v1.1** met
   - meer moeilijke en heel makkelijke vragen (nieuwe seeds; procedureel, goedkoop);
   - een tweede verbale woordenlijst (opnieuw blind gevalideerd), want verbaal is de bottleneck.
3. Bekende zwakte: sjablonen en woordenlijsten zijn herkenbaar. Wie een sjabloon doorheeft,
   wordt er sneller in (een vorm van oefeneffect die ook na de inloopfase kan bestaan).

---

# Vraagbank v1.1 (23 december 2026)

**3473 gegenereerde vragen + 30 handvragen; 3494 actief** (9 automatisch afgekeurd als inhoudelijk dubbel).

Toegevoegd, in aparte bestanden `gen-v11-*.json` (v1-vragen onaangeroerd, bewaakt door het bouwscript):
- **Randvragen** met nieuwe seeds: heel makkelijke en heel moeilijke reeksen en matrices, drie-bewerkingen en
  het nieuwe makkelijke type ‘precies dezelfde figuur’, 7 nieuwe kwantitatieve sjablonen (inhalen, mengen,
  terugrekenen na korting, verhoudingen in een groep, wisselgeld, minuten, helft/kwart), langere en kortere
  cijferreeksen (tot 10 vooruit, 9 achteruit, 8 sorteren) en snelheidsitems aan beide uitersten.
- **Tweede verbale woordenlijst** (`lexicon_nl_2.py`): geen doelwoorden uit lijst 1, nadruk op heel gangbare en
  zeldzame woorden. Afleiders door AI 1 (5 vooraf handmatig vervangen omdat ze synoniem waren van het juiste
  antwoord), blinde controle door AI 2: 198 → **177 goedgekeurd**. Afgekeurd o.a. ‘schoon’ en ‘klaar’
  (Vlaams anders), ‘baldadig’ (twijfelachtig synoniem), ‘oehoeën’ (geen gangbaar woord).
- **Dubbels over de hele bank** worden bij het bouwen herkend (zelfde reeks, zelfde blokfiguur, zelfde cijferreeks,
  zelfde vraagtekst) en op ‘afgekeurd’ gezet. Dat ving 6 gegenereerde vragen die gelijk waren aan een handvraag
  (bv. spiegelklok 3:40) en 3 reeksen die twee generatoren toevallig allebei maakten.

## Simulatie v1.1 (`docs/simulatie-vraagbank-v1-1.md`)
| | v1 | v1.1 |
|---|---|---|
| Bank volstaat (1 sessie/week) | tot week 49 | langer dan 52 weken |
| Meetmarge week 52, θ = −1 | ±15,0 | ±13,3 |
| Meetmarge week 52, θ = +2 | ±18,3 | ±13,9 |
| Meetmarge week 52, θ = 0 / +1 | ±10,9 / ±13,6 | ±11,5 / ±11,4 |
| Dekking één sessie | 92,5–96,5% | 93–97,5% |

Verbaal blijft het kleinste domein (470 actief ≈ 78 weken). Een derde woordenlijst kan later met hetzelfde proces.
