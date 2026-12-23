"""Export naar CSV, JSON en Markdown (Obsidian-vriendelijk). Elke score met interval."""
from __future__ import annotations

import csv
import io
import json

from . import service as svc
from .engine import DOMAIN_LABELS, DOMAINS

DISCLAIMER = ("Dit is een persoonlijke schatting op basis van vragen waarvan de moeilijkheid is geschat, "
              "niet gekalibreerd op een normgroep. Het is geen officiële IQ-test en geen diagnose. "
              "Het 95%-interval bevat meetfout plus onzekerheid over de normering; de meetmarge (alleen meetfout) "
              "geldt voor vergelijken van eigen weken. Het interval is belangrijker dan het middelste getal.")


def _all_sessions(con, pid):
    return con.execute("SELECT * FROM session WHERE profiel_id = ? AND status = 'klaar' ORDER BY start, id", (pid,)).fetchall()


def _domains(con, sid):
    return {r["domein"]: svc.score_block(r["theta"], r["se"]) | {"aantal": r["aantal"]}
            for r in con.execute("SELECT * FROM domain_score WHERE sessie_id = ?", (sid,))}


def to_json(con, pid: int) -> dict:
    profile = svc.profile_dict(svc.get_profile(con, pid))
    dash = svc.dashboard(con, pid)
    sessions = []
    for s in _all_sessions(con, pid):
        d = svc.session_summary(con, s)
        d["domeinen"] = _domains(con, s["id"])
        d["antwoorden"] = [
            {k: r[k] for k in ("volgorde", "vraag_id", "correct", "responstijd_ms", "timeout", "theta_na_antwoord", "se_na_antwoord")}
            for r in con.execute("SELECT * FROM response WHERE sessie_id = ? ORDER BY volgorde", (s["id"],))]
        sessions.append(d)
    seen = [dict(r) for r in con.execute("SELECT vraag_id, datum FROM seen_question WHERE profiel_id = ? ORDER BY datum", (pid,))]
    return {"formaat": "myiq-export/1", "toelichting": DISCLAIMER, "profiel": profile, "gewogen_gemiddelde": dash["totaal"],
            "trend": dash["trend"], "domeinprofiel": dash["domeinprofiel"], "snelheid": dash["snelheid"],
            "sessies": sessions, "geziene_vragen": seen}


def to_csv(con, pid: int) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    head = ["sessie_id", "datum", "type", "volgnummer", "inloopfase", "iq_schatting", "interval_onder_95", "interval_boven_95",
            "meetmarge_onder_95", "meetmarge_boven_95", "theta", "se", "snelheid_iq", "snelheid_onder_95", "snelheid_boven_95", "aantal_vragen",
            "slaap_uren", "slaap_kwaliteit", "vermoeidheid", "stress", "storingen", "cafeine", "alcohol", "notities", "vlaggen"]
    for d in DOMAINS:
        head += [f"{d}_iq", f"{d}_onder_95", f"{d}_boven_95"]
    w.writerow(head)
    for s in _all_sessions(con, pid):
        sm = svc.session_summary(con, s)
        sc, sp, ctx = sm["score"] or {}, sm["snelheid"] or {}, sm["context"] or {}
        row = [s["id"], s["start"], s["type"], s["volgnummer"] or "", int(bool(s["inloopfase"])), sc.get("iq"), sc.get("onder"), sc.get("boven"),
               sc.get("meet_onder"), sc.get("meet_boven"), f"{s['theta']:.4f}", f"{s['se']:.4f}", sp.get("iq", ""), sp.get("onder", ""), sp.get("boven", ""), s["aantal_vragen"] or "",
               ctx.get("slaap_uren", ""), ctx.get("slaap_kwaliteit", ""), ctx.get("vermoeidheid", ""), ctx.get("stress", ""),
               "" if "storingen" not in ctx else int(ctx["storingen"]), ctx.get("cafeine", ""), ctx.get("alcohol", ""), ctx.get("notities", ""),
               ",".join(sm["vlaggen"])]
        doms = _domains(con, s["id"])
        for d in DOMAINS:
            v = doms.get(d)
            row += [v["iq"], v["onder"], v["boven"]] if v else ["", "", ""]
        w.writerow(row)
    return buf.getvalue()


def _fmt(sb):
    return "—" if not sb else f"{sb['iq']} (95%: {sb['onder']}–{sb['boven']}; meetmarge {sb['meet_onder']}–{sb['meet_boven']})"


def to_markdown(con, pid: int) -> str:
    dash = svc.dashboard(con, pid)
    p = dash["profiel"]
    lines = ["---", f"profiel: {p['naam']}", f"geboortejaar: {p['geboortejaar'] or ''}", f"export: {svc.now_iso()}",
             f"aantal_weeksessies: {dash['aantal_sessies']}", "tags: [myiq, iq-schatting]", "---", "",
             f"# MyIQ — {p['naam']}", "", f"> {DISCLAIMER}", ""]
    if p["is_demo"]:
        lines += ["> **Demo-profiel met fictieve gegevens** (spec sectie 14).", ""]
    t = dash["totaal"]
    if t:
        lines += [f"**Gewogen schatting:** {_fmt(t)} over {dash['aantal_sessies']} weeksessie(s).", ""]
    tr = dash["trend"]
    if tr["reden"] == "stabiel_binnen_meetfout":
        lines.append("**Trend:** stabiel binnen de meetfout.")
    elif tr["significant"]:
        lines.append(f"**Trend:** {tr['reden']}, {tr['helling_iq_per_maand']:+.1f} IQ-punten per maand (±{tr['marge_iq_per_maand']:.1f}).")
    else:
        lines.append("**Trend:** nog te weinig sessies om een trend te beoordelen.")
    lines += ["", "## Weeksessies", "", "| # | datum | schatting (95%-interval) | inloop | vragen | context |", "|---|---|---|---|---|---|"]
    for s in dash["sessies"]:
        ctx = s["context"]
        ctxs = "onbekend" if not ctx else ", ".join(f"{k} {v}" for k, v in ctx.items() if k != "notities")
        lines.append(f"| {s['volgnummer']} | {s['start'][:10]} | {_fmt(s['score'])} | {'ja' if s['inloopfase'] else ''} | {s['aantal_vragen'] or ''} | {ctxs} |")
    lines += ["", "## Domeinprofiel (alle weeksessies samen)", "", "| domein | schatting (95%) | t.o.v. totaal |", "|---|---|---|"]
    for d, v in dash["domeinprofiel"]["domeinen"].items():
        cmp_ = v.get("vergelijking")
        verdict = "apart gerapporteerd" if v.get("apart") else ("binnen de meetfout" if not cmp_ or not cmp_["betekenisvol"] else f"duidelijk {cmp_['richting']}")
        lines.append(f"| {DOMAIN_LABELS[d]} | {_fmt(v['score'])} | {verdict} |")
    if dash["oefensessies"]:
        lines += ["", "## Oefensessies (tellen niet mee)", ""]
        for s in dash["oefensessies"]:
            lines.append(f"- {s['start'][:10]}: {_fmt(s['score'])}")
    lines.append("")
    return "\n".join(lines)


def export(con, pid: int, fmt: str) -> tuple[str, str, str]:
    """(inhoud, mime, bestandsnaam)."""
    p = svc.get_profile(con, pid)
    slug = "".join(ch if ch.isalnum() else "-" for ch in p["naam"].lower()).strip("-") or "profiel"
    if fmt == "csv":
        return to_csv(con, pid), "text/csv; charset=utf-8", f"myiq-{slug}.csv"
    if fmt == "json":
        return json.dumps(to_json(con, pid), ensure_ascii=False, indent=1), "application/json; charset=utf-8", f"myiq-{slug}.json"
    if fmt in ("md", "markdown"):
        return to_markdown(con, pid), "text/markdown; charset=utf-8", f"MyIQ - {p['naam']}.md"
    raise svc.AppError("Onbekend exportformaat (csv, json of md).")
