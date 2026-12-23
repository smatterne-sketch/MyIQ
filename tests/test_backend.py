"""Backend-tests: meetmodel, sessieflow, kernregels, export, verwijdering.

Draaien: python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import csv
import io
import json
import math
import os
import random
import re
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from iqmeter import aggregate as agg, db, demo, export, service as svc  # noqa: E402
from iqmeter.bank import Question, load_items, normalize  # noqa: E402
from iqmeter.engine import DOMAINS, CatSession, StopRule, score_session  # noqa: E402
from iqmeter.irt import ItemParams, eap, information, iq_interval, p_correct  # noqa: E402
from iqmeter.server import load_bank, make_server  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
HAND = os.path.join(ROOT, "data", "vragen", "handvragen.json")


def fresh_con(with_bank=True, hand_only=False):
    con = db.connect(":memory:")
    if hand_only:
        db.sync_questions(con, load_items(HAND))
    elif with_bank:
        load_bank(con)
    return con


def key_of(con, qid):
    return json.loads(con.execute("SELECT data FROM question WHERE id=?", (qid,)).fetchone()[0])["sleutel"]["juist"]


def play(con, sid, rng, p_ok=0.6):
    """Speel een sessie uit met willekeurige juist/fout-antwoorden."""
    shown = []
    while True:
        nq = svc.next_question(con, sid)
        if nq["klaar"]:
            return shown
        qid = nq["vraag"]["id"]
        assert '"sleutel"' not in json.dumps(nq) and '"uitleg"' not in json.dumps(nq), "sleutel mag nooit naar de client"
        shown.append(qid)
        ans = key_of(con, qid) if rng.random() < p_ok else "__fout__"
        if nq["vraag"]["inhoud"]["antwoordvorm"] == "keuze" and ans == "__fout__":
            k = key_of(con, qid)
            ans = (k + 1) % len(nq["vraag"]["inhoud"]["opties"])
        svc.answer(con, sid, qid, ans, client_ms=1500)


def small_bank(con, per_domain=2):
    """Geforceerde kleine bank: vervang alles door per_domain vragen per domein."""
    con.execute("DELETE FROM question")
    qs = []
    for d in DOMAINS:
        for k in range(per_domain):
            raw = {"id": f"T-{d[:2]}-{k}", "domein": d, "type": "test", "a": 1.2, "b": -1 + k, "tijdslimiet_s": 60,
                   "geschatte_tijd_s": 10, "taalgebonden": False, "bron": {"soort": "test"}, "versie": 1, "status": "actief",
                   "inhoud": {"antwoordvorm": "getal", "vraag": f"{k}+1"}, "sleutel": {"juist": str(k + 1)}}
            qs.append(Question(raw))
    db.sync_questions(con, qs)


class TestIRT(unittest.TestCase):
    def test_probability_and_guessing_floor(self):
        self.assertAlmostEqual(p_correct(0.5, 1.3, 0.5), 0.5)
        self.assertAlmostEqual(p_correct(0.5, 1.3, 0.5, 0.25), 0.625)
        self.assertGreater(p_correct(-10, 1.3, 0.5, 0.2), 0.199)

    def test_information_peaks_near_b(self):
        infos = [information(t / 10, 1.5, 0.0) for t in range(-30, 31)]
        self.assertEqual(infos.index(max(infos)), 30)

    def test_eap_finite_at_extremes(self):
        items = [ItemParams(f"x{i}", "vloeibaar", 1.5, b) for i, b in enumerate([-2, -1, 0, 1, 2] * 4)]
        th_hi, se_hi = eap([(it, True) for it in items])
        th_lo, se_lo = eap([(it, False) for it in items])
        self.assertTrue(math.isfinite(th_hi) and math.isfinite(th_lo))
        self.assertLess(th_hi, 4) ; self.assertGreater(th_lo, -4)
        th_mid, se_mid = eap([(it, i % 2 == 0) for i, it in enumerate(items)])
        self.assertGreater(se_hi, se_mid)

    def test_iq_interval(self):
        self.assertEqual(iq_interval(0.8, 0.32), (112, 103, 121))
        self.assertEqual(iq_interval(1.0, 0.30), (115, 106, 124))
        self.assertEqual(iq_interval(0.95, 0.29), (114, 106, 123))
        self.assertEqual(iq_interval(0.92, 0.28), (114, 106, 122))


class TestVraagbankV1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import glob
        cls.items = []
        for path in sorted(glob.glob(os.path.join(ROOT, "data", "vragen", "gen-*.json"))):
            cls.items += [q.raw for q in load_items(path) if q.raw["status"] != "afgekeurd"]

    def test_size_and_distribution(self):
        per = {}
        for q in self.items:
            per[q["domein"]] = per.get(q["domein"], 0) + 1
        self.assertGreaterEqual(sum(per.values()), 600)
        self.assertTrue(all(per.get(d, 0) >= 400 for d in DOMAINS), per)
        for d in DOMAINS:
            bs = [q["b"] for q in self.items if q["domein"] == d]
            self.assertGreaterEqual(sum(1 for b in bs if b <= -1.5), 50, d)   # v1.1: genoeg makkelijke vragen
            self.assertGreaterEqual(sum(1 for b in bs if b >= 1.5), 30, d)    # en genoeg moeilijke

    def test_ids_unique_and_generator_source(self):
        ids = [q["id"] for q in self.items]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(q["bron"]["soort"] == "generator" and q["bron"].get("validatie") for q in self.items))

    def test_number_series_unambiguous(self):
        from iqmeter.generatoren.reeksen import unambiguous
        for q in self.items:
            if q["type"] == "getallenreeks":
                terms = [int(x) for x in q["inhoud"]["vraag"].split("?")[1].replace("…", "").split(",") if x.strip()]
                self.assertTrue(unambiguous(terms, int(q["sleutel"]["juist"])), q["id"])

    def test_spatial_exactly_one_correct(self):
        from iqmeter.generatoren.common import norm, rotations
        for q in self.items:
            if q["type"] == "rotatie":
                shape = norm([tuple(c) for c in q["inhoud"]["figuur"]["blokken"]])
                hits = [i for i, o in enumerate(q["inhoud"]["opties"]) if norm([tuple(c) for c in o["blokken"]]) in rotations(shape)]
                self.assertEqual(hits, [q["sleutel"]["juist"]], q["id"])

    def test_verbal_all_validated(self):
        val = {}
        for f in ("verbaal_validatie.json", "verbaal2_validatie.json"):
            val.update(json.load(open(os.path.join(ROOT, "data", "bronnen", f), encoding="utf-8")))
        for q in self.items:
            if q["domein"] == "verbaal":
                self.assertTrue(val[q["id"]]["ok"], q["id"])
                self.assertTrue(val[q["id"]]["overeenkomst"], q["id"])

    def test_lexicon2_no_overlap_with_lexicon1(self):
        from iqmeter.generatoren import lexicon_nl as L1, lexicon_nl_2 as L2
        t1 = {w for w, _, _ in L1.SYNONIEMEN + L1.ANTONIEMEN}
        t2 = [w for w, _, _ in L2.SYNONIEMEN + L2.ANTONIEMEN]
        self.assertEqual(set(t2) & t1, set())
        self.assertEqual(len(t2), len(set(t2)))

    def test_identical_figure_exactly_one(self):
        from iqmeter.generatoren.common import norm
        n = 0
        for q in self.items:
            if q["type"] == "identiek":
                n += 1
                shape = norm([tuple(c) for c in q["inhoud"]["figuur"]["blokken"]])
                hits = [i for i, o in enumerate(q["inhoud"]["opties"]) if norm([tuple(c) for c in o["blokken"]]) == shape]
                self.assertEqual(hits, [q["sleutel"]["juist"]], q["id"])
        self.assertGreater(n, 100)

    def test_no_content_duplicates_across_bank(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("bouw", os.path.join(ROOT, "tools", "bouw_vraagbank.py"))
        bouw = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bouw)
        keys = [bouw.inhoudssleutel(q) for q in self.items]
        seen, dups = set(), []
        for q, k in zip(self.items, keys):
            if k in seen:
                dups.append(q["id"])
            seen.add(k)
        self.assertEqual(dups, [])
        self.assertFalse(any(q["id"] == "G-VB-0072" for q in self.items))  # afgekeurd: 'pertinent' (Vlaams anders)

    def test_options_distinct(self):
        for q in self.items:
            if q["inhoud"]["antwoordvorm"] == "keuze":
                opts = [json.dumps(o, sort_keys=True) for o in q["inhoud"]["opties"]]
                self.assertEqual(len(opts), len(set(opts)), q["id"])


class TestKalibratieOnzekerheid(unittest.TestCase):
    def test_erf_flattens_and_reduces_information(self):
        from iqmeter.irt import information_item, p_item
        sure = ItemParams("x", "vloeibaar", 1.5, 0.0)
        unsure = ItemParams("x", "vloeibaar", 1.5, 0.0, 0.0, 0.7, 0.3)
        self.assertAlmostEqual(p_item(0.0, unsure), 0.5, places=6)
        self.assertLess(p_item(1.0, unsure), p_item(1.0, sure))
        self.assertGreater(p_item(-1.0, unsure), p_item(-1.0, sure))
        self.assertLess(information_item(0.0, unsure), information_item(0.0, sure))

    def test_bank_items_carry_uncertainty(self):
        q = load_items(HAND)[0]
        self.assertEqual((q.params.sd_b, q.params.sd_loga), (0.70, 0.30))

    def test_level_interval_never_narrower_than_measurement(self):
        sb = svc.score_block(0.5, 0.05)
        self.assertLessEqual(sb["onder"], sb["meet_onder"]) ; self.assertGreaterEqual(sb["boven"], sb["meet_boven"])
        self.assertGreaterEqual(sb["marge"], 1.96 * 0.33 * 15 - 0.1)  # vloer: normering blijft onzeker


class TestBank(unittest.TestCase):
    def test_hand_bank_valid(self):
        qs = load_items(HAND)
        self.assertEqual(len(qs), 30)
        per = {}
        for q in qs:
            per[q.domain] = per.get(q.domain, 0) + 1
        self.assertEqual(per, {d: 5 for d in DOMAINS})
        bs = [q.raw["b"] for q in qs]
        self.assertLess(min(bs), -1.5) ; self.assertGreater(max(bs), 1.4)

    def test_client_view_hides_key(self):
        for q in load_items(HAND):
            v = json.dumps(q.client_view())
            self.assertNotIn('"sleutel"', v)
            self.assertNotIn('"uitleg"', v)
            self.assertNotIn(json.dumps(q.raw["uitleg"], ensure_ascii=False), v)

    def test_answer_normalisation(self):
        self.assertEqual(normalize(" 1 3 7 b f k "), "137BFK")
        self.assertEqual(normalize("45,0"), "45")
        q = [x for x in load_items(HAND) if x.id == "H-KW-05"][0]
        self.assertTrue(q.is_correct("45")) ; self.assertFalse(q.is_correct("60")) ; self.assertFalse(q.is_correct(None))


class TestEngine(unittest.TestCase):
    def test_round_robin_balance_and_stop(self):
        rng = random.Random(3)
        bank = [ItemParams(f"{d}-{i}", d, 1.4, rng.uniform(-2, 2)) for d in DOMAINS for i in range(20)]
        pool = {d: [b for b in bank if b.domain == d] for d in DOMAINS}
        cs = CatSession(rule=StopRule(target_items=36))
        while True:
            it, reason = cs.next(pool)
            if not it:
                break
            pool[it.domain].remove(it)
            cs.record(it, rng.random() < 0.5)
        n = len(cs.responses)
        self.assertEqual(n, 36)
        self.assertEqual(len(set(cs.counts.values())), 1, cs.counts)
        self.assertEqual(reason, "doellengte")

    def test_score_flags_all_correct(self):
        items = [ItemParams(f"{d}-{i}", d, 1.2, 0.0) for d in DOMAINS for i in range(4)]
        sc = score_session([(it, True) for it in items])
        self.assertIn("plafond", sc.flags)
        self.assertGreater(sc.se, 0.3)


class TestAggregate(unittest.TestCase):
    def manual(self, sessions):
        """Onafhankelijke narekening van spec 5.3 met de gedocumenteerde keuzes (zonder drift)."""
        prec, num = 1 / 1.5 ** 2, 0.0
        for i, (th, se) in enumerate(sessions, 1):
            plik = 1 / se ** 2 - 1 / 1.5 ** 2
            mlik = (th / se ** 2) / plik
            v = 1 / plik + {1: 0.26, 2: 0.20, 3: 0.13}.get(i, 0) ** 2
            prec += 1 / v
            num += mlik / v
        return num / prec, math.sqrt(1 / prec)

    def test_weighted_mean_matches_manual(self):
        demo_s = [(0.80, 0.32), (1.00, 0.30), (0.95, 0.29), (0.92, 0.28)]
        for k in range(1, 5):
            pts = [agg.SessionPoint(t, s, index=i) for i, (t, s) in enumerate(demo_s[:k], 1)]
            th, se, _ = agg.combine(pts, with_drift=False)
            mth, mse = self.manual(demo_s[:k])
            self.assertAlmostEqual(th, mth, places=10)
            self.assertAlmostEqual(se, mse, places=10)
        self.assertLess(se, min(s for _, s in demo_s))  # interval smaller dan per sessie

    def test_inloop_lower_weight(self):
        pts = [agg.SessionPoint(0.5, 0.3, index=i) for i in (1, 2, 3, 4)]
        _, _, ws = agg.combine(pts, with_drift=False)
        self.assertLess(ws[0], ws[1]) ; self.assertLess(ws[1], ws[2]) ; self.assertLess(ws[2], ws[3])

    def test_recent_weighs_more(self):
        old = agg.SessionPoint(0.5, 0.3, weeks_ago=52, index=5)
        new = agg.SessionPoint(0.5, 0.3, weeks_ago=0, index=6)
        _, _, ws = agg.combine([old, new])
        self.assertLess(ws[0], ws[1])

    def test_trend_requires_four_and_detects_real_change(self):
        flat = [agg.SessionPoint(0.5, 0.3, week_t=k, index=k + 4) for k in range(3)]
        self.assertEqual(agg.trend(flat)[3], "te_weinig_sessies")
        rising = [agg.SessionPoint(0.2 * k, 0.15, week_t=k, index=k + 4) for k in range(8)]
        self.assertTrue(agg.trend(rising)[2])


class TestServiceFlow(unittest.TestCase):
    def setUp(self):
        self.con = fresh_con()
        self.pid = svc.create_profile(self.con, "Test", 1979)["id"]

    def test_full_bank_session(self):
        rng = random.Random(4)
        s = svc.start_session(self.con, self.pid, "week")
        shown = play(self.con, s["sessie_id"], rng)
        self.assertEqual(len(shown), 36)
        res = svc.result(self.con, s["sessie_id"])
        self.assertEqual({d: v["aantal"] for d, v in res["domeinen"]["domeinen"].items()}, {d: 6 for d in DOMAINS})
        self.assertNotIn("bank_uitgeput", res["sessie"]["vlaggen"])
        for a in res["antwoorden"]:
            if a["vraag_id"].startswith("G-"):
                self.assertIn("juist_antwoord", a)   # gegenereerd: uitleg mag
            else:
                self.assertNotIn("juist_antwoord", a)  # handvraag: nooit het antwoord

    def test_session_covers_domains_and_never_repeats(self):
        self.con = fresh_con(hand_only=True)
        self.pid = svc.create_profile(self.con, "Test", 1979)["id"]
        rng = random.Random(1)
        s = svc.start_session(self.con, self.pid, "week", {"slaap_uren": 7, "vermoeidheid": 2})
        shown = play(self.con, s["sessie_id"], rng)
        self.assertEqual(len(shown), len(set(shown)))
        self.assertEqual(len(shown), 30)  # 30 handvragen: bank op na 5 rondes
        res = svc.result(self.con, s["sessie_id"])
        self.assertEqual(set(res["domeinen"]["domeinen"]), set(DOMAINS))
        self.assertIn("bank_uitgeput", res["sessie"]["vlaggen"])
        sc = res["sessie"]["score"]
        self.assertTrue(sc["onder"] < sc["iq"] < sc["boven"])
        self.assertTrue(res["sessie"]["inloopfase"])
        # tweede sessie: geen ongeziene vragen meer -> weigeren, nooit herhalen
        with self.assertRaises(svc.AppError) as cm:
            svc.start_session(self.con, self.pid, "oefening")
        self.assertEqual(cm.exception.code, "bank_uitgeput")

    def test_forced_small_bank_never_repeats(self):
        small_bank(self.con, per_domain=8)
        rng = random.Random(7)
        all_shown = []
        refused = False
        for wk in range(6):
            try:
                s = svc.start_session(self.con, self.pid, "oefening")
            except svc.AppError as e:
                self.assertEqual(e.code, "bank_uitgeput")
                refused = True
                break
            all_shown += play(self.con, s["sessie_id"], rng)
        self.assertEqual(len(all_shown), len(set(all_shown)), "vraag herhaald!")
        self.assertEqual(len(all_shown), 36)   # 48 in bank; na 36 blijven er 12 (< minimum 24) over
        self.assertTrue(refused)
        # lagere doellengte: dan kan nog een korte sessie? Nee: 12 < 24 -> blijft geweigerd
        svc.update_profile(self.con, self.pid, {"sessielengte": 24})
        with self.assertRaises(svc.AppError):
            svc.start_session(self.con, self.pid, "week")
        # databank-garantie: dubbele invoer in seen_question faalt hard
        with self.assertRaises(Exception):
            self.con.execute("INSERT INTO seen_question (profiel_id, vraag_id, datum) VALUES (?,?,?)", (self.pid, all_shown[0], "x"))

    def test_week_rule_and_practice_not_counted(self):
        small_bank(self.con, per_domain=20)
        rng = random.Random(2)
        s = svc.start_session(self.con, self.pid, "week")
        play(self.con, s["sessie_id"], rng)
        before = svc.dashboard(self.con, self.pid)["totaal"]
        with self.assertRaises(svc.AppError) as cm:
            svc.start_session(self.con, self.pid, "week")
        self.assertEqual(cm.exception.code, "week_gedaan")
        p = svc.start_session(self.con, self.pid, "oefening")
        play(self.con, p["sessie_id"], rng, p_ok=1.0)
        dash = svc.dashboard(self.con, self.pid)
        self.assertEqual(dash["totaal"], before)
        self.assertEqual(dash["aantal_sessies"], 1)
        self.assertEqual(len(dash["oefensessies"]), 1)

    def test_context_never_changes_score(self):
        small_bank(self.con, per_domain=20)
        p2 = svc.create_profile(self.con, "Twee", 1980)["id"]
        scores = []
        for pid, ctx in ((self.pid, {"slaap_uren": 3, "vermoeidheid": 5, "stress": 5, "storingen": True}), (p2, None)):
            s = svc.start_session(self.con, pid, "week", ctx)
            rng = random.Random(11)
            play(self.con, s["sessie_id"], rng)
            scores.append(svc.result(self.con, s["sessie_id"])["sessie"]["score"])
        self.assertEqual(scores[0], scores[1])

    def test_no_back_button(self):
        small_bank(self.con, per_domain=10)
        s = svc.start_session(self.con, self.pid, "week")
        q1 = svc.next_question(self.con, s["sessie_id"])
        svc.answer(self.con, s["sessie_id"], q1["vraag"]["id"], "1")
        with self.assertRaises(svc.AppError):
            svc.answer(self.con, s["sessie_id"], q1["vraag"]["id"], "2")

    def test_timeout_counts_wrong_and_flagged(self):
        small_bank(self.con, per_domain=10)
        s = svc.start_session(self.con, self.pid, "week")
        q1 = svc.next_question(self.con, s["sessie_id"])
        qid = q1["vraag"]["id"]
        svc.answer(self.con, s["sessie_id"], qid, key_of(self.con, qid), timeout=True)
        r = self.con.execute("SELECT correct, timeout FROM response WHERE vraag_id=?", (qid,)).fetchone()
        self.assertEqual((r["correct"], r["timeout"]), (0, 1))

    def test_reject_question_recomputes(self):
        small_bank(self.con, per_domain=20)
        s = svc.start_session(self.con, self.pid, "week")
        shown = play(self.con, s["sessie_id"], random.Random(5))
        before = svc.result(self.con, s["sessie_id"])["sessie"]["score"]
        out = svc.set_question_status(self.con, shown[0], "afgekeurd")
        self.assertEqual(out["herberekende_sessies"], [s["sessie_id"]])
        after = svc.result(self.con, s["sessie_id"])
        self.assertIn("bevat_afgekeurde_vraag", after["sessie"]["vlaggen"])
        self.assertNotEqual(before["theta"], after["sessie"]["score"]["theta"])

    def test_export_and_full_delete(self):
        small_bank(self.con, per_domain=20)
        s = svc.start_session(self.con, self.pid, "week", {"slaap_uren": 7})
        play(self.con, s["sessie_id"], random.Random(9))
        c, mime, _ = export.export(self.con, self.pid, "csv")
        rows = list(csv.DictReader(io.StringIO(c), delimiter=";"))
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["interval_onder_95"] and rows[0]["interval_boven_95"])
        j = json.loads(export.export(self.con, self.pid, "json")[0])
        self.assertEqual(len(j["sessies"][0]["antwoorden"]), 36)
        md = export.export(self.con, self.pid, "md")[0]
        self.assertIn("95%", md)
        svc.delete_profile(self.con, self.pid)
        for t in ("profile", "session", "response", "seen_question", "domain_score", "aggregate"):
            n = self.con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            self.assertEqual(n, 0, t)


class TestDemo(unittest.TestCase):
    def test_demo_matches_spec(self):
        con = fresh_con()
        pid = demo.seed_demo(con)
        d = svc.dashboard(con, pid)
        got = [(s["score"]["iq"], s["score"]["meet_onder"], s["score"]["meet_boven"], s["inloopfase"]) for s in d["sessies"]]
        self.assertEqual(got, [(112, 103, 121, True), (115, 106, 124, True), (114, 106, 123, True), (114, 106, 122, False)])
        t = d["totaal"]
        self.assertTrue(113 <= t["iq"] <= 115, t)
        self.assertLess(t["meet_boven"] - t["meet_onder"], min(s["score"]["meet_boven"] - s["score"]["meet_onder"] for s in d["sessies"]))
        self.assertEqual((t["meet_onder"], t["meet_boven"]), (109, 119))
        # niveau-interval bevat ook de normeringsonzekerheid: altijd breder
        self.assertEqual((t["onder"], t["boven"]), (103, 125))
        self.assertEqual(d["trend"]["reden"], "stabiel_binnen_meetfout")
        doms = d["domeinprofiel"]["domeinen"]
        self.assertEqual(doms["vloeibaar"]["score"]["iq"], 118)
        self.assertTrue(d["domeinprofiel"]["alle_binnen_meetfout"])
        self.assertEqual(demo.seed_demo(con), pid)  # idempotent


class TestHonestyAudit(unittest.TestCase):
    """Spec 10: UI-teksten bevatten nergens 'officieel IQ'; geen punt zonder interval."""

    def files(self):
        for base in ("web", "iqmeter"):
            for dp, _, fs in os.walk(os.path.join(ROOT, base)):
                for f in fs:
                    if f.endswith((".js", ".html", ".css", ".py")):
                        yield os.path.join(dp, f)

    def test_no_official_iq_claim(self):
        bad = []
        for f in self.files():
            txt = open(f, encoding="utf-8").read()
            for m in re.finditer(r"offici[eë]+le?\s+IQ", txt, re.I):
                ctx = txt[max(0, m.start() - 30):m.end()]
                if not re.search(r"(geen|niet|nooit)\b[^.]{0,25}$", txt[max(0, m.start() - 30):m.start()], re.I):
                    bad.append((os.path.relpath(f, ROOT), ctx))
        self.assertEqual(bad, [])

    def test_ui_renders_scores_only_via_interval_formatter(self):
        js = open(os.path.join(ROOT, "web", "app.js"), encoding="utf-8").read()
        # elke weergave van .iq loopt via fmtScore()/scoreHtml() die het interval meeneemt
        uses = [m.start() for m in re.finditer(r"\.iq\b", js)]
        for pos in uses:
            line = js[js.rfind("\n", 0, pos) + 1: js.find("\n", pos)]
            self.assertTrue("INTERVAL-OK" in line or "function fmtScore" in line or "function scoreHtml" in line,
                            f"score zonder interval-formatter: {line.strip()}")


class TestOwnerAndBackup(unittest.TestCase):
    def test_first_tailscale_user_becomes_owner(self):
        import tempfile
        from iqmeter import server as srv

        class H:
            def __init__(self, login):
                self.headers = {"Tailscale-User-Login": login} if login else {}
        with tempfile.TemporaryDirectory() as d:
            app = srv.App(os.path.join(d, "t.db"), demo_data=False)
            self.assertTrue(srv.owner_ok(app, H("sven@example.com")))      # eerste = eigenaar
            self.assertFalse(srv.owner_ok(app, H("petra@example.com")))    # andere gebruiker: geen beheer
            self.assertTrue(srv.owner_ok(app, H("SVEN@example.com")))
            app.owner = "petra@example.com, x@y.z"                          # expliciet ingesteld wint
            self.assertTrue(srv.owner_ok(app, H("petra@example.com")))
            self.assertFalse(srv.owner_ok(app, H("sven@example.com")))

    def test_backup_roundtrip(self):
        import sqlite3
        import tempfile
        from iqmeter.backup import backup
        with tempfile.TemporaryDirectory() as d:
            dbp = os.path.join(d, "m.db")
            con = db.connect(dbp)
            pid = svc.create_profile(con, "B", 1980)["id"]
            out = backup(dbp, os.path.join(d, "backups"), keep=2)
            n = sqlite3.connect(out).execute("SELECT COUNT(*) FROM profile WHERE id=?", (pid,)).fetchone()[0]
            self.assertEqual(n, 1)


class TestHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv, cls.app = make_server(":memory:", "127.0.0.1", 0)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def call(self, method, path, body=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read().decode(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(), e.headers

    def test_flow_over_http(self):
        st, body, _ = self.call("GET", "/")
        self.assertEqual(st, 200) ; self.assertIn("MyIQ", body)
        st, body, _ = self.call("GET", "/api/profielen")
        self.assertEqual(st, 200, body)
        self.assertIn("Demo", [p["naam"] for p in json.loads(body)["profielen"]])
        st, body, _ = self.call("POST", "/api/profielen", {"naam": "Sven", "geboortejaar": 1979})
        pid = json.loads(body)["id"]
        st, body, _ = self.call("POST", f"/api/profiel/{pid}/sessies", {"type": "week", "context": {"overgeslagen": True}})
        sid = json.loads(body)["sessie_id"]
        st, body, _ = self.call("GET", f"/api/sessie/{sid}/volgende")
        q = json.loads(body)
        self.assertNotIn("sleutel", body)
        self.assertEqual(q["vraag"]["domein"], "vloeibaar")
        st, body, _ = self.call("POST", f"/api/sessie/{sid}/antwoord", {"vraag_id": q["vraag"]["id"], "antwoord": 0, "responstijd_ms": 4000})
        self.assertEqual(st, 200)
        st, body, h = self.call("GET", f"/api/profiel/{pid}/export?formaat=md")
        self.assertEqual(st, 200) ; self.assertIn("attachment", h["Content-Disposition"])
        st, body, _ = self.call("DELETE", f"/api/profiel/{pid}", {"bevestig": "nee"})
        self.assertEqual(st, 400)
        st, body, _ = self.call("DELETE", f"/api/profiel/{pid}", {"bevestig": "VERWIJDER"})
        self.assertEqual(st, 200)
        st, _, _ = self.call("GET", "/api/../../etc/passwd")
        self.assertEqual(st, 404)


if __name__ == "__main__":
    unittest.main()
