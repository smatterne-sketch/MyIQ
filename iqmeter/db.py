"""SQLite-opslag (spec 7). Eén bestand, lokaal/homeserver. Geen cloud, geen tracking."""
from __future__ import annotations

import json
import sqlite3

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS profile (
  id INTEGER PRIMARY KEY,
  naam TEXT NOT NULL,
  geboortejaar INTEGER,
  taal TEXT NOT NULL DEFAULT 'nl',
  aangemaakt TEXT NOT NULL,
  sessielengte INTEGER NOT NULL DEFAULT 36,
  herinnering_dag INTEGER,              -- 0 = maandag ... 6 = zondag, NULL = geen
  is_demo INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS question (
  id TEXT PRIMARY KEY,
  domein TEXT NOT NULL,
  type TEXT NOT NULL,
  a REAL NOT NULL,
  b REAL NOT NULL,
  c REAL NOT NULL,
  tijdslimiet_s INTEGER NOT NULL,
  geschatte_tijd_s INTEGER NOT NULL,
  taalgebonden INTEGER NOT NULL,
  bron TEXT NOT NULL,                   -- JSON: handmatig/AI/generator + parameters
  versie INTEGER NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('actief','gepauzeerd','afgekeurd')),
  data TEXT NOT NULL,                   -- volledige vraag (JSON), incl. sleutel
  aantal_getoond INTEGER NOT NULL DEFAULT 0,
  aantal_correct INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS session (
  id INTEGER PRIMARY KEY,
  profiel_id INTEGER NOT NULL REFERENCES profile(id) ON DELETE CASCADE,
  start TEXT NOT NULL,
  einde TEXT,
  type TEXT NOT NULL CHECK (type IN ('week','oefening')),
  status TEXT NOT NULL CHECK (status IN ('bezig','klaar','afgebroken')),
  context TEXT,                         -- JSON of NULL (= context onbekend)
  volgnummer INTEGER,                   -- n-de afgeronde weeksessie
  inloopfase INTEGER NOT NULL DEFAULT 0,
  start_theta REAL NOT NULL DEFAULT 0,
  start_speed REAL NOT NULL DEFAULT 0,
  doel_vragen INTEGER NOT NULL DEFAULT 36,
  theta REAL, se REAL,
  iq_schatting INTEGER, interval_onder INTEGER, interval_boven INTEGER,
  snelheid_theta REAL, snelheid_se REAL,
  aantal_vragen INTEGER,
  stopreden TEXT,
  vlaggen TEXT,                         -- JSON-lijst
  is_demo INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS response (
  id INTEGER PRIMARY KEY,
  sessie_id INTEGER NOT NULL REFERENCES session(id) ON DELETE CASCADE,
  vraag_id TEXT NOT NULL REFERENCES question(id),
  volgorde INTEGER NOT NULL,
  getoond_op INTEGER NOT NULL,          -- ms sinds epoch (server)
  beantwoord_op INTEGER,
  antwoord TEXT,
  correct INTEGER,
  responstijd_ms INTEGER,
  timeout INTEGER NOT NULL DEFAULT 0,
  theta_na_antwoord REAL,
  se_na_antwoord REAL,
  UNIQUE (sessie_id, vraag_id)
);

-- Harde uniciteit: nooit dezelfde vraag twee keer aan hetzelfde profiel.
CREATE TABLE IF NOT EXISTS seen_question (
  profiel_id INTEGER NOT NULL REFERENCES profile(id) ON DELETE CASCADE,
  vraag_id TEXT NOT NULL REFERENCES question(id),
  datum TEXT NOT NULL,
  PRIMARY KEY (profiel_id, vraag_id)
);

CREATE TABLE IF NOT EXISTS domain_score (
  sessie_id INTEGER NOT NULL REFERENCES session(id) ON DELETE CASCADE,
  domein TEXT NOT NULL,
  theta REAL NOT NULL,
  se REAL NOT NULL,
  aantal INTEGER NOT NULL,
  PRIMARY KEY (sessie_id, domein)
);

CREATE TABLE IF NOT EXISTS aggregate (
  profiel_id INTEGER PRIMARY KEY REFERENCES profile(id) ON DELETE CASCADE,
  gewogen_theta REAL, gewogen_se REAL,
  aantal_sessies INTEGER NOT NULL,
  laatst_bijgewerkt TEXT NOT NULL,
  trend_helling REAL, trend_se REAL,
  trend_significant INTEGER NOT NULL DEFAULT 0,
  trend_reden TEXT
);

CREATE INDEX IF NOT EXISTS idx_session_profiel ON session(profiel_id, start);
CREATE INDEX IF NOT EXISTS idx_response_sessie ON response(sessie_id, volgorde);
"""


def connect(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=10, isolation_level=None, check_same_thread=False)  # toegang geserialiseerd via server.LOCK
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    con.executescript(SCHEMA)
    migrate(con)
    return con


def migrate(con: sqlite3.Connection) -> None:
    """Kleine, idempotente schemamigraties voor bestaande databases."""
    cols = {r[1] for r in con.execute("PRAGMA table_info(profile)")}
    if "eigenaar_login" not in cols:
        # Tailscale-login van wie dit profiel bezit (NULL = nog niet toegewezen / lokaal)
        con.execute("ALTER TABLE profile ADD COLUMN eigenaar_login TEXT")


def sync_questions(con: sqlite3.Connection, questions) -> int:
    """Vragen uit JSON in de database zetten. Status/statistieken in de DB blijven behouden."""
    n = 0
    con.execute("BEGIN")
    try:
        n = _sync(con, questions)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    return n


def _sync(con, questions) -> int:
    n = 0
    for q in questions:
        r = q.raw
        row = con.execute("SELECT versie, status FROM question WHERE id = ?", (q.id,)).fetchone()
        if row is None:
            con.execute(
                "INSERT INTO question (id, domein, type, a, b, c, tijdslimiet_s, geschatte_tijd_s, taalgebonden, bron, versie, status, data)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (q.id, q.domain, r["type"], r["a"], r["b"], q.guess, r["tijdslimiet_s"], r["geschatte_tijd_s"],
                 int(bool(r["taalgebonden"])), json.dumps(r["bron"], ensure_ascii=False), r["versie"], r["status"],
                 json.dumps(r, ensure_ascii=False)))
            n += 1
        elif row["versie"] < r["versie"]:
            con.execute(
                "UPDATE question SET domein=?, type=?, a=?, b=?, c=?, tijdslimiet_s=?, geschatte_tijd_s=?, taalgebonden=?, bron=?, versie=?, data=? WHERE id=?",
                (q.domain, r["type"], r["a"], r["b"], q.guess, r["tijdslimiet_s"], r["geschatte_tijd_s"],
                 int(bool(r["taalgebonden"])), json.dumps(r["bron"], ensure_ascii=False), r["versie"], json.dumps(r, ensure_ascii=False), q.id))
            n += 1
    return n
