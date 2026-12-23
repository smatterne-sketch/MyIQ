"""Twee gebruikers via Tailscale-logins: elk ziet alleen zijn eigen profielen."""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from iqmeter import db  # noqa: E402
from iqmeter.server import make_server  # noqa: E402

SVEN, PETRA, VREEMD = "sven@example.com", "petra@example.com", "iemand@example.com"


class TweeGebruikers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        dbp = os.path.join(cls.tmp.name, "myiq.db")
        # bestaande database van vóór de logins: één profiel zonder eigenaar
        con = db.connect(dbp)
        con.execute("INSERT INTO profile (naam, geboortejaar, aangemaakt) VALUES ('Sven oud', 1979, '2026-12-23T20:00:00+01:00')")
        con.close()
        os.environ["MYIQ_TAILSCALE_VERPLICHT"] = "1"
        cls.srv, cls.app = make_server(dbp, "127.0.0.1", 0, True, owner=SVEN, gebruikers=f"{SVEN}=Sven,{PETRA}=Petra")
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        os.environ.pop("MYIQ_TAILSCALE_VERPLICHT", None)
        cls.tmp.cleanup()

    def call(self, who, method, path, body=None):
        hdr = {"Content-Type": "application/json"}
        if who:
            hdr["Tailscale-User-Login"] = who
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method=method,
                                     data=json.dumps(body).encode() if body is not None else None, headers=hdr)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_flow(self):
        # vreemde login en geen login: geen toegang
        self.assertEqual(self.call(VREEMD, "GET", "/api/profielen")[0], 403)
        self.assertEqual(self.call(None, "GET", "/api/profielen")[0], 403)

        # Sven: oud profiel wordt automatisch van hem; info toont zijn naam en beheer
        st, info = self.call(SVEN, "GET", "/api/info")
        self.assertEqual((info["gebruiker"]["naam"], info["beheer_toegestaan"]), ("Sven", True))
        st, r = self.call(SVEN, "GET", "/api/profielen")
        namen = {p["naam"] for p in r["profielen"]}
        self.assertEqual(namen, {"Sven oud", "Demo"})
        sven_pid = next(p["id"] for p in r["profielen"] if p["naam"] == "Sven oud")
        self.assertNotIn("eigenaar_login", json.dumps(r))   # login niet naar de browser

        # Petra: ziet alleen demo, maakt eigen profiel, geen beheer
        st, info = self.call(PETRA, "GET", "/api/info")
        self.assertEqual((info["gebruiker"]["naam"], info["beheer_toegestaan"]), ("Petra", False))
        self.assertEqual({p["naam"] for p in self.call(PETRA, "GET", "/api/profielen")[1]["profielen"]}, {"Demo"})
        st, p = self.call(PETRA, "POST", "/api/profielen", {"naam": "Petra", "geboortejaar": 1987})
        petra_pid = p["id"]
        self.assertEqual({x["naam"] for x in self.call(PETRA, "GET", "/api/profielen")[1]["profielen"]}, {"Petra", "Demo"})
        self.assertEqual(self.call(PETRA, "GET", "/api/beheer/vragen")[0], 403)

        # Petra kan niets van Sven zien of doen (404 = bestaat niet voor haar)
        for method, path, body in [("GET", f"/api/profiel/{sven_pid}/dashboard", None), ("GET", f"/api/profiel/{sven_pid}/export?formaat=json", None),
                                   ("POST", f"/api/profiel/{sven_pid}/sessies", {"type": "week"}), ("PATCH", f"/api/profiel/{sven_pid}", {"naam": "x"}),
                                   ("DELETE", f"/api/profiel/{sven_pid}", {"bevestig": "VERWIJDER"})]:
            self.assertEqual(self.call(PETRA, method, path, body)[0], 404, path)

        # Sessie van Petra: Sven kan er niet in
        st, s = self.call(PETRA, "POST", f"/api/profiel/{petra_pid}/sessies", {"type": "week", "context": {"overgeslagen": True}})
        sid = s["sessie_id"]
        self.assertEqual(self.call(PETRA, "GET", f"/api/sessie/{sid}/volgende")[0], 200)
        self.assertEqual(self.call(SVEN, "GET", f"/api/sessie/{sid}/volgende")[0], 404)
        self.assertEqual(self.call(SVEN, "POST", f"/api/sessie/{sid}/afbreken")[0], 404)
        self.assertEqual(self.call(SVEN, "GET", f"/api/profiel/{petra_pid}/dashboard")[0], 404)

        # Demo-profiel: iedereen mag kijken, alleen de eigenaar mag het wijzigen
        demo = next(p["id"] for p in self.call(PETRA, "GET", "/api/profielen")[1]["profielen"] if p["is_demo"])
        self.assertEqual(self.call(PETRA, "GET", f"/api/profiel/{demo}/dashboard")[0], 200)
        self.assertEqual(self.call(PETRA, "DELETE", f"/api/profiel/{demo}", {"bevestig": "VERWIJDER"})[0], 403)

        # Na herstart blijft de scheiding (staat in de database)
        con = sqlite3.connect(self.app.db_path)
        owners = dict(con.execute("SELECT naam, eigenaar_login FROM profile WHERE is_demo = 0").fetchall())
        self.assertEqual(owners, {"Sven oud": SVEN, "Petra": PETRA})


if __name__ == "__main__":
    unittest.main()
