# MyIQ — wekelijkse IQ-schatting met eerlijke foutmarge

Persoonlijke webapp: adaptieve wekelijkse test (IRT), 6 domeinen, altijd een 95%-interval,
precisie-gewogen gemiddelde over weken, inloopfase voor het oefeneffect. Geen officiële IQ-test.
Specificatie: Obsidian-vault `Projects/IQ-meter/IQ-meter - specificatie.md`.

## Starten (lokaal)
```bash
python3 -m iqmeter.server            # http://127.0.0.1:8090, db in .data/myiq.db
MYIQ_HOST=0.0.0.0 MYIQ_PORT=8090 python3 -m iqmeter.server
```
Alleen Python 3.11+ standaardbibliotheek (sqlite3, http.server). Geen pip-installatie nodig.
Omgevingsvariabelen: zie `iqmeter/server.py` (MYIQ_DB, MYIQ_PORT, MYIQ_HOST, MYIQ_EIGENAAR, MYIQ_DEMO).

## Uitrollen op de homeserver
Zie `docs/uitrol.md`: Docker + eigen Tailscale-toestel → https://myiq.tail479979.ts.net (alleen tailnet).

## Testen
```bash
python3 -m unittest discover -s tests -v              # backend, kernregels, export, audit (25 tests)
cd tests/ui && npm install && node ui.test.mjs        # headless Chrome (CHROME=pad), 35 checks
python3 sim/simulate.py --reps 500 --persons 100      # checkpoint 2 → docs/simulatie-checkpoint2.md
python3 sim/varianten.py 400                          # prior/stopregel-varianten
python3 tools/maak_handvragen.py                      # 30 handvragen + regelcheck opnieuw bouwen
```

## Structuur
- `iqmeter/irt.py` meetmodel · `engine.py` adaptieve sessie · `aggregate.py` gemiddelde/inloop/trend
- `iqmeter/service.py` sessieflow en regels · `db.py` SQLite · `export.py` CSV/JSON/Markdown · `demo.py` demo-data (spec 14)
- `web/` webapp (vanilla JS, responsive) · `data/vragen/` vraagbank · `sim/` checkpoint 2 · `docs/` meetmodel en simulatiecijfers

## Stand
- Checkpoint 1 (prototype, 30 handvragen) en 2 (simulatie) klaar. Zie `docs/meetmodel.md`.
- Ongekalibreerde moeilijkheid: ERF + apart niveau-interval. Zie `docs/kalibratie-onzekerheid.md`.
- Checkpoint 3: vraagbank v1, 2262 vragen uit generatoren. Zie `docs/vraagbank-v1.md`.
  Opnieuw bouwen: `python3 tools/bouw_vraagbank.py` (weigert bestaande vragen te wijzigen).
- Vraagbank v1.1: 3494 actieve vragen (randvragen + tweede verbale woordenlijst), volstaat > 1 jaar. Zie `docs/vraagbank-v1.md`.
- Volgende: checkpoint 4 (echte weken), checkpoint 5 (eerlijkheidsaudit), daarna deployment homeserver.
