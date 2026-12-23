"""Demo-data uit spec sectie 14: profiel "Demo" (1979), 4 fictieve weeksessies.

De sessiescores (theta, SE) zijn exact de waarden uit de specificatie; de
IQ-getallen en intervallen worden door de app zelf berekend (100 + 15θ ± 1,96·SE·15)
en komen overeen met de spec: 112 [103–121], 115 [106–124], 114 [106–123], 114 [106–122].
Domeinscores van sessie 4: IQ ± marge uit de spec omgezet naar θ en SE.
Fictieve sessies hebben geen individuele antwoorden.
"""
from __future__ import annotations

import datetime as dt
import json

from . import service as svc
from .irt import Z95

DEMO_SESSIONS = [
    # (startdatum, theta, se, context)
    ("2026-11-25T19:30:00+01:00", 0.80, 0.32, None),
    ("2026-12-02T19:45:00+01:00", 1.00, 0.30, None),
    ("2026-12-09T20:00:00+01:00", 0.95, 0.29, {"slaap_uren": 7.0, "slaap_kwaliteit": 4, "vermoeidheid": 2, "stress": 2, "storingen": False}),
    ("2026-12-16T19:15:00+01:00", 0.92, 0.28, {"slaap_uren": 6.0, "slaap_kwaliteit": 3, "vermoeidheid": 3, "stress": 3, "storingen": True,
                                                "notities": "Fictief: kinderen thuis, één keer gestoord."}),
]
DEMO_DOMAINS_S4 = {  # domein: (IQ, ± marge 95%)
    "vloeibaar": (118, 9), "verbaal": (108, 10), "ruimtelijk": (116, 10),
    "werkgeheugen": (110, 11), "snelheid": (105, 8), "kwantitatief": (115, 10),
}


def seed_demo(con) -> int:
    row = con.execute("SELECT id FROM profile WHERE is_demo = 1 AND naam = 'Demo'").fetchone()
    if row:
        return row["id"]
    p = svc.create_profile(con, "Demo", 1979, is_demo=True)
    pid = p["id"]
    for i, (start, th, se, ctx) in enumerate(DEMO_SESSIONS, 1):
        est, lo, hi = svc.iq_interval(th, se)
        end = (dt.datetime.fromisoformat(start) + dt.timedelta(minutes=21)).isoformat()
        cur = con.execute(
            "INSERT INTO session (profiel_id, start, einde, type, status, context, volgnummer, inloopfase, theta, se, iq_schatting,"
            " interval_onder, interval_boven, aantal_vragen, stopreden, vlaggen, is_demo, doel_vragen)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (pid, start, end, "week", "klaar", json.dumps(ctx) if ctx else None, i, int(i <= 3), th, se, est, lo, hi,
             None, "demo", json.dumps(["demo_fictief"]), 1, 36))
        if i == 4:
            sid = cur.lastrowid
            sp = DEMO_DOMAINS_S4["snelheid"]
            con.execute("UPDATE session SET snelheid_theta = ?, snelheid_se = ? WHERE id = ?",
                        ((sp[0] - 100) / 15, sp[1] / (Z95 * 15), sid))
            for d, (iq, marge) in DEMO_DOMAINS_S4.items():
                con.execute("INSERT INTO domain_score (sessie_id, domein, theta, se, aantal) VALUES (?,?,?,?,?)",
                            (sid, d, (iq - 100) / 15, marge / (Z95 * 15), 6))
    svc.recompute_aggregate(con, pid)
    return pid
