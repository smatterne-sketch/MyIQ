"""HTTP-server (stdlib): JSON-API + statische webapp. Geen externe afhankelijkheden.

Omgevingsvariabelen:
  MYIQ_DB         pad naar SQLite-bestand (standaard ./.data/myiq.db)
  MYIQ_PORT       poort (standaard 8090)
  MYIQ_HOST       bind-adres (standaard 127.0.0.1)
  MYIQ_EIGENAAR   Tailscale-login(s) van de eigenaar (komma's). Alleen de eigenaar ziet
                  het vraagbank-beheer (met de juiste antwoorden).
                  Niet gezet: de eerste Tailscale-gebruiker die de app opent wordt eigenaar
                  (opgeslagen naast de database in eigenaar.txt). Zonder Tailscale-header
                  (lokaal/ontwikkeling) is beheer open.
  MYIQ_DEMO       '0' = geen demo-profiel aanmaken (standaard aan).
"""
from __future__ import annotations

import glob
import json
import mimetypes
import os
import re
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

from . import db, demo, export, service as svc
from .bank import load_items
from .engine import DOMAIN_LABELS, DOMAINS, SPEED_IN_TOTAL
from . import aggregate as agg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")
BANK_GLOB = os.path.join(ROOT, "data", "vragen", "*.json")
LOCK = threading.Lock()
MAX_BODY = 64 * 1024


def load_bank(con) -> int:
    n = 0
    for path in sorted(glob.glob(BANK_GLOB)):
        n += db.sync_questions(con, load_items(path))
    return n


class App:
    def __init__(self, db_path: str, demo_data: bool = True, owner: str | None = None):
        self.db_path = db_path
        self.owner = owner
        self.owner_file = None if db_path == ":memory:" else os.path.join(os.path.dirname(os.path.abspath(db_path)), "eigenaar.txt")
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.con = db.connect(db_path)
        load_bank(self.con)
        if demo_data:
            demo.seed_demo(self.con)


ROUTES = []


def route(method, pattern):
    rx = re.compile("^" + pattern + "$")

    def deco(fn):
        ROUTES.append((method, rx, fn))
        return fn
    return deco


@route("GET", r"/api/info")
def r_info(app, h, m, body, q):
    return {"app": "MyIQ", "domeinen": [{"id": d, "label": DOMAIN_LABELS[d]} for d in DOMAINS],
            "snelheid_in_totaal": SPEED_IN_TOTAL, "inloop_sessies": agg.INLOOP_SESSIONS,
            "inloop_sd": agg.INLOOP_SD, "drift_sd_per_jaar": agg.DRIFT_SD_PER_YEAR,
            "vragen_in_bank": app.con.execute("SELECT COUNT(*) FROM question WHERE status='actief'").fetchone()[0],
            "beheer_toegestaan": owner_ok(app, h)}


@route("GET", r"/api/profielen")
def r_profiles(app, h, m, body, q):
    return {"profielen": svc.list_profiles(app.con)}


@route("POST", r"/api/profielen")
def r_profile_new(app, h, m, body, q):
    return svc.create_profile(app.con, body.get("naam"), body.get("geboortejaar") or None)


@route("PATCH", r"/api/profiel/(\d+)")
def r_profile_upd(app, h, m, body, q):
    return svc.update_profile(app.con, int(m[1]), body)


@route("DELETE", r"/api/profiel/(\d+)")
def r_profile_del(app, h, m, body, q):
    if body.get("bevestig") != "VERWIJDER":
        raise svc.AppError("Bevestig met het woord VERWIJDER.")
    return svc.delete_profile(app.con, int(m[1]))


@route("GET", r"/api/profiel/(\d+)/dashboard")
def r_dash(app, h, m, body, q):
    return svc.dashboard(app.con, int(m[1]))


@route("POST", r"/api/profiel/(\d+)/sessies")
def r_start(app, h, m, body, q):
    return svc.start_session(app.con, int(m[1]), body.get("type", "week"), body.get("context"))


@route("GET", r"/api/sessie/(\d+)/volgende")
def r_next(app, h, m, body, q):
    return svc.next_question(app.con, int(m[1]))


@route("POST", r"/api/sessie/(\d+)/antwoord")
def r_answer(app, h, m, body, q):
    return svc.answer(app.con, int(m[1]), body.get("vraag_id"), body.get("antwoord"), body.get("responstijd_ms"), body.get("timeout", False))


@route("POST", r"/api/sessie/(\d+)/afbreken")
def r_abandon(app, h, m, body, q):
    return svc.abandon(app.con, int(m[1]))


@route("GET", r"/api/sessie/(\d+)/resultaat")
def r_result(app, h, m, body, q):
    return svc.result(app.con, int(m[1]))


@route("GET", r"/api/profiel/(\d+)/export")
def r_export(app, h, m, body, q):
    fmt = (q.get("formaat") or ["json"])[0]
    content, mime, name = export.export(app.con, int(m[1]), fmt)
    return ("raw", content, mime, name)


def _stored_owner(app) -> str:
    if app.owner_file and os.path.exists(app.owner_file):
        with open(app.owner_file, encoding="utf-8") as f:
            return f.read().strip()
    return ""


def owner_ok(app, h) -> bool:
    login = (h.headers.get("Tailscale-User-Login") or "").strip().lower()
    if app.owner:
        allowed = [x.strip().lower() for x in app.owner.split(",") if x.strip()]
        return login in allowed
    if not login:
        return app.owner_file is None or not os.environ.get("MYIQ_TAILSCALE_VERPLICHT")   # lokaal/ontwikkeling
    stored = _stored_owner(app)
    if not stored and app.owner_file:
        # eerste Tailscale-gebruiker wordt eigenaar (alleen bereikbaar binnen het eigen tailnet)
        with open(app.owner_file, "w", encoding="utf-8") as f:
            f.write(login + "\n")
        os.chmod(app.owner_file, 0o600)
        stored = login
    return stored.lower() == login


@route("GET", r"/api/beheer/vragen")
def r_q_list(app, h, m, body, q):
    if not owner_ok(app, h):
        raise svc.AppError("Alleen de eigenaar.", 403)
    return {"vragen": svc.list_questions(app.con)}


@route("POST", r"/api/beheer/vraag/([A-Za-z0-9_\-]+)/status")
def r_q_status(app, h, m, body, q):
    if not owner_ok(app, h):
        raise svc.AppError("Alleen de eigenaar.", 403)
    return svc.set_question_status(app.con, m[1], body.get("status"))


class Handler(BaseHTTPRequestHandler):
    app: App = None  # gezet in make_server
    server_version = "MyIQ/1"

    def log_message(self, fmt, *args):
        if os.environ.get("MYIQ_LOG"):
            super().log_message(fmt, *args)

    def _send(self, status, payload, mime="application/json; charset=utf-8", filename=None):
        data = payload if isinstance(payload, bytes) else (payload.encode("utf-8") if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; connect-src 'self'")
        if filename:
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(filename)}")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _api(self, method):
        url = urlparse(self.path)
        body = {}
        if method in ("POST", "PATCH", "DELETE"):
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                return self._send(413, {"fout": "Te groot"})
            if n:
                try:
                    body = json.loads(self.rfile.read(n) or b"{}")
                except json.JSONDecodeError:
                    return self._send(400, {"fout": "Ongeldige JSON"})
        for meth, rx, fn in ROUTES:
            m = rx.match(url.path)
            if m and meth == method:
                try:
                    with LOCK:
                        res = fn(self.app, self, m, body if isinstance(body, dict) else {}, parse_qs(url.query))
                except svc.AppError as e:
                    return self._send(e.status, {"fout": str(e), "code": e.code})
                except Exception:
                    traceback.print_exc()
                    return self._send(500, {"fout": "Interne fout"})
                if isinstance(res, tuple) and res and res[0] == "raw":
                    return self._send(200, res[1], res[2], res[3])
                return self._send(200, res)
        return self._send(404, {"fout": "Niet gevonden"})

    def _static(self):
        path = urlparse(self.path).path
        if path == "/gezond":
            return self._send(200, {"ok": True})
        if path in ("/", ""):
            path = "/index.html"
        full = os.path.normpath(os.path.join(WEB, path.lstrip("/")))
        if not full.startswith(WEB + os.sep) or not os.path.isfile(full):
            full = os.path.join(WEB, "index.html")
        mime = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if mime.startswith("text/") or mime in ("application/javascript", "application/json", "image/svg+xml"):
            mime += "; charset=utf-8"
        with open(full, "rb") as f:
            self._send(200, f.read(), mime)

    def do_GET(self):
        if self.path.startswith("/api/"):
            # eigenaar vastleggen bij het eerste bezoek via Tailscale (zoals Depot 79)
            owner_ok(self.app, self)
            return self._api("GET")
        return self._static()

    do_HEAD = do_GET

    def do_POST(self):
        return self._api("POST")

    def do_PATCH(self):
        return self._api("PATCH")

    def do_DELETE(self):
        return self._api("DELETE")


def make_server(db_path: str, host: str = "127.0.0.1", port: int = 8090, demo_data: bool = True, owner: str | None = None):
    app = App(db_path, demo_data, owner)
    handler = type("BoundHandler", (Handler,), {"app": app})
    return ThreadingHTTPServer((host, port), handler), app


def main():
    db_path = os.environ.get("MYIQ_DB", os.path.join(ROOT, ".data", "myiq.db"))
    host = os.environ.get("MYIQ_HOST", "127.0.0.1")
    port = int(os.environ.get("MYIQ_PORT", "8090"))
    srv, _ = make_server(db_path, host, port, os.environ.get("MYIQ_DEMO", "1") != "0", os.environ.get("MYIQ_EIGENAAR") or None)
    print(f"MyIQ luistert op http://{host}:{port}  (db: {db_path})", file=sys.stderr)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
