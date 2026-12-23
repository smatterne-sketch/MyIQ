"""Applicatielogica: profielen, sessieflow, resultaten, dashboard, beheer.

Kernregels (spec 8) die hier afgedwongen worden:
 1. Nooit dezelfde vraag twee keer aan hetzelfde profiel: seen_question heeft
    PRIMARY KEY (profiel_id, vraag_id); kandidaten worden vooraf gefilterd en
    het wegschrijven faalt hard bij een dubbele.
 2. Elke score wordt samen met zijn 95%-interval berekend (score_block()).
 4. Oefensessies tellen nooit mee in het gemiddelde.
 5. Context wordt opgeslagen en getoond, nooit in de berekening gebruikt.
 6. Sessie 1-3 = inloopfase: label + lagere weging (aggregate.INLOOP_SD).
"""
from __future__ import annotations

import datetime as dt
import json
import math
import sqlite3
import time
from zoneinfo import ZoneInfo

from . import aggregate as agg
from .bank import Question
from .engine import DOMAIN_LABELS, DOMAINS, SPEED_DOMAIN, CatSession, StopRule, in_total, score_session
from .irt import Z95, ItemParams, iq_interval
from .onzekerheid import level_sd, voor_bron

TZ = ZoneInfo("Europe/Brussels")
GRACE_MS = 5000          # marge bovenop de tijdslimiet (laden/netwerk)
SESSION_LENGTHS = (24, 36, 48)


class AppError(Exception):
    def __init__(self, msg: str, status: int = 400, code: str = "fout"):
        super().__init__(msg)
        self.status = status
        self.code = code


def now_ms() -> int:
    return int(time.time() * 1000)


def now_iso() -> str:
    return dt.datetime.now(TZ).isoformat(timespec="seconds")


def parse_iso(s: str) -> dt.datetime:
    d = dt.datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=TZ)


def iso_week(s: str) -> tuple[int, int]:
    y, w, _ = parse_iso(s).astimezone(TZ).isocalendar()
    return y, w


def score_block(theta: float | None, se: float | None) -> dict | None:
    """Een score bestaat in deze app ALLEEN samen met zijn 95%-interval(len).

    onder/boven = NIVEAU-interval: meetfout + onzekerheid over de normering
    (vraagmoeilijkheid geschat, niet gekalibreerd; onzekerheid.LEVEL_SD).
    meet_onder/meet_boven = enkel meetfout: voor trend en vergelijken van je eigen weken,
    waar een systematische verschuiving wegvalt.
    """
    if theta is None or se is None:
        return None
    est, mlo, mhi = iq_interval(theta, se)
    tot = math.sqrt(se * se + level_sd() ** 2)
    _, lo, hi = iq_interval(theta, tot)
    return {"theta": round(theta, 4), "se": round(se, 4), "iq": est, "onder": lo, "boven": hi,
            "marge": round(Z95 * tot * 15, 1), "meet_onder": mlo, "meet_boven": mhi, "meet_marge": round(Z95 * se * 15, 1),
            "normering_sd_iq": round(level_sd() * 15, 1)}


# ------------------------------------------------------------------ vragen
def load_question(con, qid: str) -> Question:
    row = con.execute("SELECT data, status FROM question WHERE id = ?", (qid,)).fetchone()
    if not row:
        raise AppError(f"Onbekende vraag {qid}", 404)
    raw = json.loads(row["data"])
    raw["status"] = row["status"]
    return Question(raw)


def params_of(con, qids: list[str]) -> dict[str, ItemParams]:
    if not qids:
        return {}
    marks = ",".join("?" * len(qids))
    rows = con.execute(f"SELECT id, domein, a, b, c, bron FROM question WHERE id IN ({marks})", qids).fetchall()
    return {r["id"]: _ip(r) for r in rows}


def _ip(r) -> ItemParams:
    sb, sa = voor_bron(r["bron"])
    return ItemParams(r["id"], r["domein"], r["a"], r["b"], r["c"], sb, sa)


def unseen_by_domain(con, profiel_id: int) -> dict[str, list[ItemParams]]:
    rows = con.execute(
        "SELECT id, domein, a, b, c, bron FROM question q WHERE status = 'actief' AND NOT EXISTS"
        " (SELECT 1 FROM seen_question s WHERE s.profiel_id = ? AND s.vraag_id = q.id) ORDER BY id",
        (profiel_id,)).fetchall()
    out = {d: [] for d in DOMAINS}
    for r in rows:
        out.setdefault(r["domein"], []).append(_ip(r))
    return out


# ------------------------------------------------------------------ profielen
def get_profile(con, pid: int) -> sqlite3.Row:
    row = con.execute("SELECT * FROM profile WHERE id = ?", (pid,)).fetchone()
    if not row:
        raise AppError("Profiel niet gevonden", 404)
    return row


def profile_dict(row) -> dict:
    d = dict(row)
    d.pop("eigenaar_login", None)   # login niet naar de browser sturen
    d["is_demo"] = bool(d["is_demo"])
    year = dt.datetime.now(TZ).year
    d["leeftijd_waarschuwing"] = bool(d["geboortejaar"]) and (year - int(d["geboortejaar"])) < 16
    return d


def list_profiles(con, login: str | None = None) -> list[dict]:
    """Alle profielen (lokaal) of alleen die van deze login + het demo-profiel."""
    if login is None:
        rows = con.execute("SELECT * FROM profile ORDER BY is_demo, id")
    else:
        rows = con.execute("SELECT * FROM profile WHERE is_demo = 1 OR lower(eigenaar_login) = ? ORDER BY is_demo, id", (login,))
    return [profile_dict(r) for r in rows]


def claim_orphans(con, login: str) -> int:
    """Profielen van vóór de logins (eigenaar_login leeg) toewijzen aan de eigenaar van de app."""
    return con.execute("UPDATE profile SET eigenaar_login = ? WHERE eigenaar_login IS NULL AND is_demo = 0", (login,)).rowcount


def create_profile(con, naam: str, geboortejaar: int | None, is_demo: bool = False, eigenaar_login: str | None = None) -> dict:
    naam = (naam or "").strip()
    if not naam or len(naam) > 60:
        raise AppError("Geef een naam (max. 60 tekens).")
    if geboortejaar is not None:
        geboortejaar = int(geboortejaar)
        if not 1900 <= geboortejaar <= dt.datetime.now(TZ).year:
            raise AppError("Ongeldig geboortejaar.")
    cur = con.execute("INSERT INTO profile (naam, geboortejaar, aangemaakt, is_demo, eigenaar_login) VALUES (?,?,?,?,?)",
                      (naam, geboortejaar, now_iso(), int(is_demo), eigenaar_login))
    return profile_dict(get_profile(con, cur.lastrowid))


def update_profile(con, pid: int, data: dict) -> dict:
    get_profile(con, pid)
    if "naam" in data:
        naam = (data["naam"] or "").strip()
        if not naam:
            raise AppError("Naam mag niet leeg zijn.")
        con.execute("UPDATE profile SET naam = ? WHERE id = ?", (naam[:60], pid))
    if "geboortejaar" in data:
        gj = data["geboortejaar"]
        con.execute("UPDATE profile SET geboortejaar = ? WHERE id = ?", (int(gj) if gj else None, pid))
    if "sessielengte" in data:
        n = int(data["sessielengte"])
        if n not in SESSION_LENGTHS:
            raise AppError("Sessielengte moet 24, 36 of 48 vragen zijn.")
        con.execute("UPDATE profile SET sessielengte = ? WHERE id = ?", (n, pid))
    if "herinnering_dag" in data:
        d = data["herinnering_dag"]
        if d is not None and d != "" and not 0 <= int(d) <= 6:
            raise AppError("Ongeldige dag.")
        con.execute("UPDATE profile SET herinnering_dag = ? WHERE id = ?", (None if d in (None, "") else int(d), pid))
    return profile_dict(get_profile(con, pid))


def delete_profile(con, pid: int) -> dict:
    """Volledige verwijdering: profiel + sessies + antwoorden + gezien-lijst + scores."""
    get_profile(con, pid)
    con.execute("BEGIN")
    try:
        counts = {
            "sessies": con.execute("SELECT COUNT(*) FROM session WHERE profiel_id = ?", (pid,)).fetchone()[0],
            "antwoorden": con.execute("SELECT COUNT(*) FROM response r JOIN session s ON s.id = r.sessie_id WHERE s.profiel_id = ?", (pid,)).fetchone()[0],
        }
        # cascade via foreign keys; expliciet voor de zekerheid
        con.execute("DELETE FROM response WHERE sessie_id IN (SELECT id FROM session WHERE profiel_id = ?)", (pid,))
        con.execute("DELETE FROM domain_score WHERE sessie_id IN (SELECT id FROM session WHERE profiel_id = ?)", (pid,))
        con.execute("DELETE FROM session WHERE profiel_id = ?", (pid,))
        con.execute("DELETE FROM seen_question WHERE profiel_id = ?", (pid,))
        con.execute("DELETE FROM aggregate WHERE profiel_id = ?", (pid,))
        con.execute("DELETE FROM profile WHERE id = ?", (pid,))
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    return {"verwijderd": True, **counts}


# ------------------------------------------------------------------ sessies
def week_sessions(con, pid: int, include_running: bool = False):
    statuses = ("klaar", "bezig") if include_running else ("klaar",)
    marks = ",".join("?" * len(statuses))
    return con.execute(
        f"SELECT * FROM session WHERE profiel_id = ? AND type = 'week' AND status IN ({marks}) ORDER BY start, id",
        (pid, *statuses)).fetchall()


def running_session(con, pid: int):
    return con.execute("SELECT * FROM session WHERE profiel_id = ? AND status = 'bezig' ORDER BY id DESC LIMIT 1", (pid,)).fetchone()


def week_done(con, pid: int) -> bool:
    this = iso_week(now_iso())
    return any(iso_week(s["start"]) == this for s in week_sessions(con, pid))


def bank_status(con, pid: int, rule: StopRule) -> dict:
    pool = unseen_by_domain(con, pid)
    per = {d: len(pool.get(d, [])) for d in DOMAINS}
    total = sum(per.values())
    enough = total >= rule.min_items and all(v > 0 for v in per.values())
    return {"ongezien_per_domein": per, "ongezien_totaal": total, "genoeg_voor_sessie": enough,
            "minimum_nodig": rule.min_items}


def rule_for(profile) -> StopRule:
    n = int(profile["sessielengte"] or 36)
    return StopRule(min_items=min(24, n), target_items=n, max_items=48)


def clean_context(ctx) -> dict | None:
    if not ctx or not isinstance(ctx, dict) or ctx.get("overgeslagen"):
        return None
    out = {}
    if ctx.get("slaap_uren") not in (None, ""):
        out["slaap_uren"] = max(0.0, min(24.0, float(ctx["slaap_uren"])))
    for k in ("slaap_kwaliteit", "vermoeidheid", "stress"):
        if ctx.get(k) not in (None, ""):
            v = int(ctx[k])
            if not 1 <= v <= 5:
                raise AppError(f"{k} moet tussen 1 en 5 liggen.")
            out[k] = v
    if ctx.get("storingen") not in (None, ""):
        out["storingen"] = bool(ctx["storingen"])
    for k in ("cafeine", "alcohol"):
        if ctx.get(k) not in (None, ""):
            out[k] = str(ctx[k])[:40]
    if ctx.get("notities"):
        out["notities"] = str(ctx["notities"])[:500]
    return out or None


def start_session(con, pid: int, type_: str = "week", context=None) -> dict:
    profile = get_profile(con, pid)
    if type_ not in ("week", "oefening"):
        raise AppError("Onbekend sessietype.")
    run = running_session(con, pid)
    if run:
        raise AppError("Er loopt nog een sessie. Hervat of stop die eerst.", 409, "sessie_bezig")
    if type_ == "week" and week_done(con, pid):
        raise AppError("Je weeksessie van deze week is al gedaan. Een oefensessie mag wel, maar telt niet mee.", 409, "week_gedaan")
    rule = rule_for(profile)
    bs = bank_status(con, pid, rule)
    if not bs["genoeg_voor_sessie"]:
        raise AppError(
            f"De vraagbank heeft voor dit profiel nog maar {bs['ongezien_totaal']} ongeziene vragen "
            f"(minimum {rule.min_items}, elk domein minstens één). Vragen worden nooit herhaald, dus er kan nu geen nieuwe sessie starten.",
            409, "bank_uitgeput")
    ctx = clean_context(context)
    prev = week_sessions(con, pid)
    agg_row = con.execute("SELECT gewogen_theta FROM aggregate WHERE profiel_id = ?", (pid,)).fetchone()
    start_theta = agg_row["gewogen_theta"] if agg_row and agg_row["gewogen_theta"] is not None else 0.0
    speeds = [(s["snelheid_theta"], s["snelheid_se"]) for s in prev if s["snelheid_theta"] is not None]
    start_speed = speeds[-1][0] if speeds else 0.0
    inloop = int(type_ == "week" and len(prev) < agg.INLOOP_SESSIONS)
    cur = con.execute(
        "INSERT INTO session (profiel_id, start, type, status, context, inloopfase, start_theta, start_speed, doel_vragen, is_demo)"
        " VALUES (?,?,?,?,?,?,?,?,?,?)",
        (pid, now_iso(), type_, "bezig", json.dumps(ctx, ensure_ascii=False) if ctx else None, inloop,
         start_theta, start_speed, rule.target_items, profile["is_demo"]))
    return {"sessie_id": cur.lastrowid, "inloopfase": bool(inloop), "volgnummer_verwacht": len(prev) + 1 if type_ == "week" else None}


def get_session(con, sid: int) -> sqlite3.Row:
    row = con.execute("SELECT * FROM session WHERE id = ?", (sid,)).fetchone()
    if not row:
        raise AppError("Sessie niet gevonden", 404)
    return row


def _answered(con, sid: int):
    return con.execute("SELECT * FROM response WHERE sessie_id = ? AND beantwoord_op IS NOT NULL ORDER BY volgorde", (sid,)).fetchall()


def _cat_from_db(con, sess) -> CatSession:
    rule = StopRule(min_items=min(24, sess["doel_vragen"]), target_items=sess["doel_vragen"], max_items=48)
    cs = CatSession(sess["start_theta"], sess["start_speed"], rule)
    rows = _answered(con, sess["id"])
    par = params_of(con, [r["vraag_id"] for r in rows])
    for r in rows:
        cs.record(par[r["vraag_id"]], bool(r["correct"]))
    return cs


def _limit_ms(q: Question) -> int:
    return q.presentation_ms() + int(q.raw["tijdslimiet_s"]) * 1000


def _record_answer(con, sess, resp_row, q: Question, answer, client_ms, timeout_flag: bool) -> dict:
    t = now_ms()
    elapsed = t - resp_row["getoond_op"] - q.presentation_ms()
    limit = int(q.raw["tijdslimiet_s"]) * 1000
    timeout = bool(timeout_flag) or elapsed > limit + GRACE_MS
    rt = elapsed
    if isinstance(client_ms, (int, float)) and 0 <= client_ms <= max(elapsed, 0) + 2000:
        rt = int(client_ms)
    correct = (not timeout) and q.is_correct(answer)
    con.execute(
        "UPDATE response SET beantwoord_op=?, antwoord=?, correct=?, responstijd_ms=?, timeout=? WHERE id=?",
        (t, None if answer is None else str(answer)[:100], int(correct), max(int(rt), 0), int(timeout), resp_row["id"]))
    con.execute("UPDATE question SET aantal_correct = aantal_correct + ? WHERE id = ?", (int(correct), q.id))
    # theta/SE na dit antwoord (gerapporteerde schaal, prior N(0,1))
    cs = _cat_from_db(con, sess)
    th, se = cs.reported()
    con.execute("UPDATE response SET theta_na_antwoord=?, se_na_antwoord=? WHERE id=?", (th, se, resp_row["id"]))
    return {"timeout": timeout}


def next_question(con, sid: int) -> dict:
    sess = get_session(con, sid)
    if sess["status"] != "bezig":
        return {"klaar": True, "sessie_id": sid, "status": sess["status"]}
    pid = sess["profiel_id"]
    pending = con.execute("SELECT * FROM response WHERE sessie_id = ? AND beantwoord_op IS NULL", (sid,)).fetchone()
    if pending:
        q = load_question(con, pending["vraag_id"])
        elapsed = now_ms() - pending["getoond_op"]
        remaining = _limit_ms(q) - elapsed
        interrupted_wm = q.presentation_ms() > 0 and elapsed > 3000
        if remaining <= 0 or interrupted_wm:
            _record_answer(con, sess, pending, q, None, None, True)
        else:
            return _question_payload(con, sess, q, pending["volgorde"], remaining_ms=remaining, hervat=True)
    cs = _cat_from_db(con, sess)
    pool = unseen_by_domain(con, pid)
    item, reason = cs.next(pool)
    if item is None:
        return finalize(con, sid, reason)
    q = load_question(con, item.id)
    volg = len(cs.responses) + 1
    con.execute("BEGIN")
    try:
        # harde regel 1: faalt met IntegrityError als deze vraag al gezien is
        con.execute("INSERT INTO seen_question (profiel_id, vraag_id, datum) VALUES (?,?,?)", (pid, q.id, now_iso()))
        con.execute("INSERT INTO response (sessie_id, vraag_id, volgorde, getoond_op) VALUES (?,?,?,?)", (sid, q.id, volg, now_ms()))
        con.execute("UPDATE question SET aantal_getoond = aantal_getoond + 1 WHERE id = ?", (q.id,))
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    return _question_payload(con, sess, q, volg, remaining_ms=_limit_ms(q), hervat=False, cs=cs)


def _question_payload(con, sess, q: Question, volg: int, remaining_ms: int, hervat: bool, cs: CatSession | None = None) -> dict:
    cs = cs or _cat_from_db(con, sess)
    counts = dict(cs.counts)
    first_of_domain = counts.get(q.domain, 0) == 0 and not hervat
    n_dom_active = 6
    return {
        "klaar": False,
        "sessie_id": sess["id"],
        "type": sess["type"],
        "inloopfase": bool(sess["inloopfase"]),
        "volgnummer": volg,
        "doel_vragen": sess["doel_vragen"],
        "ronde": (volg - 1) // n_dom_active + 1,
        "einde_ronde_na_deze": volg % n_dom_active == 0,
        "domein_label": DOMAIN_LABELS[q.domain],
        "eerste_van_domein": first_of_domain,
        "resterend_ms": max(int(remaining_ms), 0),
        "hervat": hervat,
        "vraag": q.client_view(),
    }


def answer(con, sid: int, vraag_id: str, antwoord, client_ms=None, timeout=False) -> dict:
    sess = get_session(con, sid)
    if sess["status"] != "bezig":
        raise AppError("Deze sessie is afgelopen.", 409)
    pending = con.execute("SELECT * FROM response WHERE sessie_id = ? AND beantwoord_op IS NULL", (sid,)).fetchone()
    if not pending or pending["vraag_id"] != vraag_id:
        raise AppError("Dit is niet de openstaande vraag (geen terugknop: eerdere antwoorden liggen vast).", 409, "niet_open")
    q = load_question(con, vraag_id)
    res = _record_answer(con, sess, pending, q, antwoord, client_ms, bool(timeout))
    # Vooruitkijken (zonder iets te tonen of als gezien te markeren): is de sessie klaar,
    # en welk domein komt hierna? Zo kan de app pauzes en instructies tonen VOOR de
    # volgende vraag geserveerd wordt en haar timer start.
    cs = _cat_from_db(con, sess)
    item, reason = cs.next(unseen_by_domain(con, sess["profiel_id"]))
    counts = cs.counts
    # Geen feedback juist/fout tijdens de sessie.
    return {"ok": True, "timeout": res["timeout"], "sessie_klaar": item is None, "stopreden": reason,
            "volgend_domein": item.domain if item else None,
            "volgend_domein_nieuw": bool(item) and counts.get(item.domain, 0) == 0,
            "einde_ronde": _round_end(cs, item)}


def _round_end(cs: CatSession, item) -> bool:
    """True als het volgende item een nieuwe ronde begint (alle actieve domeinen even vaak gehad)."""
    if item is None or not cs.responses:
        return False
    seen_domains = {i.domain for i, _ in cs.responses}
    vals = {cs.counts.get(d, 0) for d in seen_domains}
    return len(vals) == 1 and cs.counts.get(item.domain, 0) == next(iter(vals))


def abandon(con, sid: int) -> dict:
    sess = get_session(con, sid)
    if sess["status"] != "bezig":
        return {"status": sess["status"]}
    con.execute("DELETE FROM response WHERE sessie_id = ? AND beantwoord_op IS NULL", (sid,))
    con.execute("UPDATE session SET status = 'afgebroken', einde = ? WHERE id = ?", (now_iso(), sid))
    return {"status": "afgebroken", "uitleg": "Afgebroken sessies tellen niet mee. De getoonde vragen blijven wel als ‘gezien’ gemarkeerd."}


def _score_rows(con, sid: int):
    """Antwoorden van een sessie als (ItemParams, correct), zonder afgekeurde vragen."""
    rows = con.execute(
        "SELECT r.*, q.status AS qstatus FROM response r JOIN question q ON q.id = r.vraag_id"
        " WHERE r.sessie_id = ? AND r.beantwoord_op IS NOT NULL ORDER BY r.volgorde", (sid,)).fetchall()
    par = params_of(con, [r["vraag_id"] for r in rows])
    used = [(par[r["vraag_id"]], bool(r["correct"])) for r in rows if r["qstatus"] != "afgekeurd"]
    rejected = [r["vraag_id"] for r in rows if r["qstatus"] == "afgekeurd"]
    return rows, used, rejected


def _store_score(con, sid: int, reason: str | None) -> None:
    rows, used, rejected = _score_rows(con, sid)
    sc = score_session(used)
    flags = list(sc.flags)
    if rejected:
        flags.append("bevat_afgekeurde_vraag")
    if reason == "bank_uitgeput":
        flags.append("bank_uitgeput")
    if any(r["timeout"] for r in rows):
        flags.append("timeouts:%d" % sum(1 for r in rows if r["timeout"]))
    est, lo, hi = iq_interval(sc.theta, sc.se)
    sp = sc.speed
    con.execute(
        "UPDATE session SET theta=?, se=?, iq_schatting=?, interval_onder=?, interval_boven=?, snelheid_theta=?, snelheid_se=?,"
        " aantal_vragen=?, vlaggen=?, stopreden=COALESCE(?, stopreden) WHERE id=?",
        (sc.theta, sc.se, est, lo, hi, sp[0] if sp else None, sp[1] if sp else None, len(rows), json.dumps(flags), reason, sid))
    con.execute("DELETE FROM domain_score WHERE sessie_id = ?", (sid,))
    for d, (th, se, n) in sc.domains.items():
        con.execute("INSERT INTO domain_score (sessie_id, domein, theta, se, aantal) VALUES (?,?,?,?,?)", (sid, d, th, se, n))


def finalize(con, sid: int, reason: str | None) -> dict:
    sess = get_session(con, sid)
    if sess["status"] == "bezig":
        n = con.execute("SELECT COUNT(*) FROM response WHERE sessie_id = ? AND beantwoord_op IS NOT NULL", (sid,)).fetchone()[0]
        if n == 0:
            con.execute("UPDATE session SET status='afgebroken', einde=?, stopreden=? WHERE id=?", (now_iso(), reason, sid))
            return {"klaar": True, "sessie_id": sid, "status": "afgebroken"}
        _store_score(con, sid, reason)
        volg = None
        if sess["type"] == "week":
            volg = len(week_sessions(con, sess["profiel_id"])) + 1
        con.execute("UPDATE session SET status='klaar', einde=?, volgnummer=?, inloopfase=? WHERE id=?",
                    (now_iso(), volg, int(volg is not None and volg <= agg.INLOOP_SESSIONS), sid))
        if sess["type"] == "week":
            recompute_aggregate(con, sess["profiel_id"])
    return {"klaar": True, "sessie_id": sid, "status": "klaar"}


# ------------------------------------------------------------------ gemiddelde
def _points(con, pid: int, sessions=None):
    sessions = sessions if sessions is not None else week_sessions(con, pid)
    now = dt.datetime.now(TZ)
    pts = []
    if not sessions:
        return pts
    t0 = parse_iso(sessions[0]["start"])
    for i, s in enumerate(sessions, 1):
        st = parse_iso(s["start"])
        pts.append(agg.SessionPoint(s["theta"], s["se"], weeks_ago=max((now - st).total_seconds(), 0) / 604800.0,
                                    week_t=(st - t0).total_seconds() / 604800.0, index=s["volgnummer"] or i))
    return pts


def recompute_aggregate(con, pid: int) -> dict | None:
    pts = _points(con, pid)
    if not pts:
        con.execute("DELETE FROM aggregate WHERE profiel_id = ?", (pid,))
        return None
    a = agg.aggregate(pts)
    con.execute(
        "INSERT INTO aggregate (profiel_id, gewogen_theta, gewogen_se, aantal_sessies, laatst_bijgewerkt, trend_helling, trend_se, trend_significant, trend_reden)"
        " VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(profiel_id) DO UPDATE SET gewogen_theta=excluded.gewogen_theta, gewogen_se=excluded.gewogen_se,"
        " aantal_sessies=excluded.aantal_sessies, laatst_bijgewerkt=excluded.laatst_bijgewerkt, trend_helling=excluded.trend_helling,"
        " trend_se=excluded.trend_se, trend_significant=excluded.trend_significant, trend_reden=excluded.trend_reden",
        (pid, a.theta, a.se, a.n_sessions, now_iso(), a.trend_slope, a.trend_se, int(a.trend_significant), a.trend_reason))
    return {"theta": a.theta, "se": a.se}


def _trend_dict(row) -> dict:
    if not row or row["trend_helling"] is None:
        reden = row["trend_reden"] if row else "te_weinig_sessies"
        return {"reden": reden, "significant": False, "helling_iq_per_maand": None}
    per_month = row["trend_helling"] * 15 * 52 / 12
    return {"reden": row["trend_reden"], "significant": bool(row["trend_significant"]),
            "helling_iq_per_maand": round(per_month, 2),
            "marge_iq_per_maand": round(Z95 * row["trend_se"] * 15 * 52 / 12, 2)}


def domain_profile(con, sessions) -> dict:
    """Domeinprofiel over alle weeksessies (precisie-gewogen, met inloop-variantie)."""
    by_dom: dict[str, list[agg.SessionPoint]] = {d: [] for d in DOMAINS}
    for i, s in enumerate(sessions, 1):
        for r in con.execute("SELECT * FROM domain_score WHERE sessie_id = ?", (s["id"],)):
            by_dom[r["domein"]].append(agg.SessionPoint(r["theta"], r["se"], index=s["volgnummer"] or i))
    out = {}
    for d, pts in by_dom.items():
        if pts:
            th, se, _ = agg.combine(pts, with_drift=False)
            out[d] = {"label": DOMAIN_LABELS[d], "score": score_block(th, se), "sessies": len(pts), "apart": d == SPEED_DOMAIN}
    return out


def attach_domain_comparison(domains: dict, total: dict | None) -> dict:
    """Regel 7: verschil kleiner dan de meetfout = geen betekenisvol verschil."""
    for d, v in domains.items():
        if v["score"] is None or total is None or v.get("apart"):
            v["vergelijking"] = None
            continue
        sig, diff = agg.domain_difference(v["score"]["theta"], v["score"]["se"], total["theta"], total["se"])
        v["vergelijking"] = {"verschil_iq": round(diff * 15, 1), "betekenisvol": sig,
                             "richting": ("sterker" if diff > 0 else "zwakker") if sig else "binnen_meetfout"}
    non_speed = [v for d, v in domains.items() if not v.get("apart") and v["score"]]
    domains_summary = {"alle_binnen_meetfout": all(not (v["vergelijking"] or {}).get("betekenisvol") for v in non_speed)}
    return {"domeinen": domains, **domains_summary}


def session_summary(con, s) -> dict:
    ctx = json.loads(s["context"]) if s["context"] else None
    return {
        "id": s["id"], "start": s["start"], "einde": s["einde"], "type": s["type"], "status": s["status"],
        "volgnummer": s["volgnummer"], "inloopfase": bool(s["inloopfase"]), "is_demo": bool(s["is_demo"]),
        "score": score_block(s["theta"], s["se"]),
        "snelheid": score_block(s["snelheid_theta"], s["snelheid_se"]),
        "aantal_vragen": s["aantal_vragen"], "stopreden": s["stopreden"],
        "vlaggen": json.loads(s["vlaggen"]) if s["vlaggen"] else [],
        "context": ctx, "context_onbekend": ctx is None,
    }


def dashboard(con, pid: int) -> dict:
    profile = get_profile(con, pid)
    sessions = week_sessions(con, pid)
    arow = con.execute("SELECT * FROM aggregate WHERE profiel_id = ?", (pid,)).fetchone()
    total = score_block(arow["gewogen_theta"], arow["gewogen_se"]) if arow else None
    pts = _points(con, pid, sessions)
    run = agg.running(pts)
    series = []
    for s, (rt, rse) in zip(sessions, run):
        d = session_summary(con, s)
        d["lopend_gemiddelde"] = score_block(rt, rse)
        series.append(d)
    dp = attach_domain_comparison(domain_profile(con, sessions), total)
    speeds = [agg.SessionPoint(s["snelheid_theta"], s["snelheid_se"], index=s["volgnummer"] or i)
              for i, s in enumerate(sessions, 1) if s["snelheid_theta"] is not None]
    speed_total = None
    if speeds:
        th, se, _ = agg.combine(speeds, with_drift=False)
        speed_total = score_block(th, se)
    oefen = [session_summary(con, s) for s in con.execute(
        "SELECT * FROM session WHERE profiel_id = ? AND type = 'oefening' AND status = 'klaar' ORDER BY start", (pid,))]
    run_s = running_session(con, pid)
    today = dt.datetime.now(TZ)
    done = week_done(con, pid)
    reminder = (not done and profile["herinnering_dag"] is not None and today.weekday() >= profile["herinnering_dag"])
    last_flags = series[-1]["vlaggen"] if series else []
    return {
        "profiel": profile_dict(profile),
        "totaal": total,
        "aantal_sessies": len(sessions),
        "inloop_bezig": 0 < len(sessions) <= agg.INLOOP_SESSIONS or len(sessions) == 0,
        "sessies": series,
        "oefensessies": oefen,
        "trend": _trend_dict(arow),
        "domeinprofiel": dp,
        "snelheid": speed_total,
        "week_gedaan": done,
        "lopende_sessie": run_s["id"] if run_s else None,
        "herinnering": reminder,
        "bank": bank_status(con, pid, rule_for(profile)),
        "laatste_vlaggen": last_flags,
    }


def result(con, sid: int) -> dict:
    s = get_session(con, sid)
    if s["status"] != "klaar":
        raise AppError("Deze sessie heeft (nog) geen resultaat.", 409)
    pid = s["profiel_id"]
    summ = session_summary(con, s)
    sess_score = summ["score"]
    doms = {}
    for r in con.execute("SELECT * FROM domain_score WHERE sessie_id = ?", (sid,)):
        doms[r["domein"]] = {"label": DOMAIN_LABELS[r["domein"]], "score": score_block(r["theta"], r["se"]),
                             "aantal": r["aantal"], "apart": r["domein"] == SPEED_DOMAIN}
    ordered = {d: doms[d] for d in DOMAINS if d in doms}
    dp = attach_domain_comparison(ordered, sess_score)
    responses = []
    for r in con.execute(
            "SELECT r.volgorde, r.vraag_id, r.correct, r.timeout, r.responstijd_ms, q.domein, q.type, q.status, q.bron FROM response r"
            " JOIN question q ON q.id = r.vraag_id WHERE r.sessie_id = ? AND r.beantwoord_op IS NOT NULL ORDER BY r.volgorde", (sid,)):
        row = {
            "volgorde": r["volgorde"], "vraag_id": r["vraag_id"], "domein": DOMAIN_LABELS[r["domein"]], "type": r["type"],
            "correct": bool(r["correct"]), "timeout": bool(r["timeout"]), "responstijd_s": round((r["responstijd_ms"] or 0) / 1000, 1),
            "afgekeurd": r["status"] == "afgekeurd",
        }
        # Spec 6.4: juiste antwoorden van handgemaakte bankvragen worden NIET getoond (bank beschermen).
        # Gegenereerde vragen zijn uniek en komen voor dit profiel nooit terug: uitleg mag.
        if json.loads(r["bron"]).get("soort") == "generator":
            q = load_question(con, r["vraag_id"])
            inh = q.raw["inhoud"]
            juist = q.raw["sleutel"]["juist"]
            row["uitleg"] = q.raw.get("uitleg", "")
            row["vraag"] = inh.get("vraag", "")
            if inh["antwoordvorm"] == "keuze":
                row["juist_antwoord"] = f"optie {'ABCDEFGH'[juist]}" if inh.get("opties_zijn_figuren") else inh["opties"][juist]
            else:
                row["juist_antwoord"] = str(juist)
        responses.append(row)
    arow = con.execute("SELECT * FROM aggregate WHERE profiel_id = ?", (pid,)).fetchone()
    total = score_block(arow["gewogen_theta"], arow["gewogen_se"]) if arow else None
    return {
        "sessie": summ,
        "domeinen": dp,
        "lopend_gemiddelde": total if s["type"] == "week" else total,
        "aantal_weeksessies": len(week_sessions(con, pid)),
        "antwoorden": responses,
        "aantal_juist": sum(1 for r in responses if r["correct"]),
    }


# ------------------------------------------------------------------ beheer
def list_questions(con) -> list[dict]:
    out = []
    for r in con.execute("SELECT id, domein, type, a, b, c, status, aantal_getoond, aantal_correct, taalgebonden, bron, versie, tijdslimiet_s, data FROM question ORDER BY id"):
        data = json.loads(r["data"])
        out.append({
            "id": r["id"], "domein": r["domein"], "type": r["type"], "a": r["a"], "b": r["b"], "c": r["c"],
            "status": r["status"], "getoond": r["aantal_getoond"], "correct": r["aantal_correct"],
            "p_waarde": round(r["aantal_correct"] / r["aantal_getoond"], 2) if r["aantal_getoond"] else None,
            "taalgebonden": bool(r["taalgebonden"]), "bron": json.loads(r["bron"]), "versie": r["versie"],
            "tijdslimiet_s": r["tijdslimiet_s"], "vraag": data["inhoud"].get("vraag"), "uitleg": data.get("uitleg"),
            "inhoud": data["inhoud"], "sleutel": data["sleutel"],
        })
    return out


def set_question_status(con, qid: str, status: str) -> dict:
    if status not in ("actief", "gepauzeerd", "afgekeurd"):
        raise AppError("Ongeldige status.")
    load_question(con, qid)
    old = con.execute("SELECT status FROM question WHERE id = ?", (qid,)).fetchone()["status"]
    con.execute("UPDATE question SET status = ? WHERE id = ?", (status, qid))
    affected = []
    if (status == "afgekeurd") != (old == "afgekeurd"):
        # Spec 13: foute vraag = afgekeurd, sessies met die vraag gemarkeerd en herberekend.
        sids = [r[0] for r in con.execute(
            "SELECT DISTINCT r.sessie_id FROM response r JOIN session s ON s.id = r.sessie_id WHERE r.vraag_id = ? AND s.status = 'klaar'", (qid,))]
        pids = set()
        for sid in sids:
            _store_score(con, sid, None)
            pids.add(get_session(con, sid)["profiel_id"])
            affected.append(sid)
        for pid in pids:
            recompute_aggregate(con, pid)
    return {"id": qid, "status": status, "herberekende_sessies": affected}
