# Ongekalibreerde vraagmoeilijkheid: realistische aanpak

Stand 23 december 2026. Vraag van Sven: geen keuze tussen "breder" of "label", maar een zo
realistisch mogelijke benadering op basis van wetenschappelijke literatuur.

## 1. Wat de literatuur zegt

| Bevinding | Bron |
|---|---|
| Geschatte vraagparameters behandelen alsof ze exact zijn, maakt vaardigheidsschattingen **vertekend en te zeker**, vooral bij kleine kalibratiesteekproeven. Oplossing: **verwachte responsfuncties (ERF)**, de kanscurve gemiddeld over de onzekerheid van de parameters. | Mislevy, Wingersky & Sheehan (1994), ETS RR-94-28; Lewis (1985) |
| Standaard-ML/EAP onderschat de onzekerheid bij voorlopige (pretest-)parameters ernstig. | Tsutakawa & Johnson (1990), *Psychometrika* |
| De gewone SE onderschat de spreiding vooral bij **hoge en lage** vaardigheid; gecorrigeerde SE's zijn daar juister. | Cheng & Yuan (2010), *Psychometrika* 75 |
| Bij adaptief testen kiest het algoritme bij voorkeur vragen met **overschatte discriminatie**: kapitaliseren op kalibratiefout, met een grote invloed op de schatting. | van der Linden & Glas (2000), *Applied Measurement in Education* |
| Effect is klein bij grote kalibratiesteekproeven, groot bij kleine. | Yang, Hansen & Cai (2012), *Educ. Psych. Measurement* |
| Moeilijkheid voorspellen zonder testdata: experts tussen r ≈ 0 en 0,9 (vaak 0,25–0,7); tekstmodellen en LLM's 0,3–0,78; LLM's **onderschatten moeilijkheid systematisch**. | ACL AIME-Con 2025; arXiv 2502.20663; arXiv 2602.06631 (ENEM) |
| Voor gegenereerde vragen (itemfamilies) modelleer je per familie een **verdeling** van parameters in plaats van een vaste waarde. | Glas & van der Linden (2003), *Applied Psych. Measurement* 27 |
| Regelgebaseerde generatoren (getallenreeksen, matrices) verklaren een groot deel van de moeilijkheid via de regels (LLTM). | Embretson (1998); Arendasy & Sommer (ANSIG, *Frontiers in Psychology* 2018) |
| Echte kalibratie van 2PL-vragen vraagt **honderden respondenten per vraag** (simulaties met 300–3000). | Ban e.a. (ACT RR 2000-11); Frontiers 2019 (continue kalibratie) |

Niet geverifieerd in de volledige tekst: de exacte verklaarde variantie bij Embretson en
Arendasy & Sommer. De waarde voor generatoren hieronder is daarom een aanname die we
in checkpoint 3 toetsen.

## 2. Wat dat betekent voor MyIQ
Met één gebruiker (of enkele gezinsleden) kan de app de vraagmoeilijkheid **nooit** zelf
kalibreren: vaardigheid en moeilijkheid zijn dan niet van elkaar te scheiden. De
onzekerheid moet dus eerlijk in het model zitten, niet alleen in een label.

De fout bestaat uit twee delen die zich verschillend gedragen:

1. **Willekeurige fout per vraag** (de ene vraag te zwaar, de andere te licht geschat).
   → **ERF**: elke vraag telt met een vervaagde kanscurve (`irt.p_item`). Het interval
   wordt daardoor vanzelf breder, en onzekere vragen leveren minder informatie bij de
   vraagkeuze (`irt.effective_a`), wat het kapitaliseren op overschatte discriminatie dempt.
   Middelt uit over vragen en weken.
2. **Systematische fout** (alle vragen samen te makkelijk of te moeilijk).
   → middelt nooit uit, ook niet na 100 weken, maar valt weg in een trend en in
   vergelijkingen tussen je eigen weken. Daarom **twee intervallen**:
   - **95%-interval (niveau)** = meetfout + normeringsonzekerheid `LEVEL_SD` = 0,33 θ (±5 IQ-punten, 1 SD). Dit staat bovenaan.
   - **Meetmarge** = alleen meetfout. Gebruikt voor grafiek, trend en weekvergelijking.

Domeinvergelijkingen tellen ook een mogelijke misplaatsing per domein mee (zonder
kalibratie weet je niet of de verbale vragen als groep even zwaar geschat zijn als de
ruimtelijke).

## 3. Gekozen waarden (`iqmeter/onzekerheid.py`)
| Bron | sd(b) | sd(log a) | Onderbouwing |
|---|---|---|---|
| handmatig / AI | 0,70 | 0,30 | r ≈ 0,7 tussen voorspelde en echte moeilijkheid → restfout √(1 − 0,49) ≈ 0,71 SD |
| generator | 0,50 | 0,25 | regelgebaseerd, r ≈ 0,85 (aanname, te toetsen in checkpoint 3) |
| gekalibreerd | eigen SE | eigen SE | pas met data van honderden mensen |
| systematisch niveau | 0,33 | — | ±5 IQ-punten (1 SD); conservatief tegenover het systematisch onderschatten door LLM's |

## 4. Resultaten
Zie `docs/simulatie-kalibratie.md` (300 virtuele personen per cel, 60 personen × 8 weken).
Elke cel toont: dekking meetinterval / dekking niveau-interval / meetmarge.

## 5. Wat dit NIET oplost
- Als de echte fout groter is dan aangenomen (sd(b) 0,9), zakt de dekking naar ±90–93%.
  De aannames zijn onderbouwd, niet gemeten.
- Het absolute niveau blijft altijd minstens ±10 punten (95%) onzeker, ook na veel weken.
  Dat is geen zwakte van de app: zonder normgroep is het de eerlijke grens.
- De enige echte remedie is kalibratiedata. Een realistische tussenstap: anonieme
  antwoorddata van meerdere (vrijwillige) gebruikers bundelen. Pas vanaf enkele
  honderden per vraag zinvol; buiten de huidige scope.
