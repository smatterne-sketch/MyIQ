"""Checkpoint 2: meetmodel-validatie met virtuele testpersonen met bekende theta.

Gebruikt exact dezelfde engine als de app (iqmeter.engine / iqmeter.aggregate).

Scenario's:
  A  Modelconform, synthetische bank van 600 vragen (doelbank checkpoint 3).
  B  Huidige bank: de 30 handvragen (data/vragen/handvragen.json).
  C  Moeilijkheid fout geschat: ware b = aangenomen b + N(0; 0,5), ware a = a * lognormaal(0; 0,25).
  D  Wekelijks gemiddelde over 8 sessies, 600-bank, nooit herhalen, met oefeneffect.
  E  Extremen (theta = -3,5 en +3,5): schatting eindig, interval breed, vlag.
  F  Continue populatie theta ~ N(0,1).

Gebruik: python3 sim/simulate.py [--reps 500] [--seed 2026] [--out docs]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from iqmeter import aggregate as agg  # noqa: E402
from iqmeter.engine import DOMAINS, SPEED_DOMAIN, CatSession, StopRule, in_total, score_session  # noqa: E402
from iqmeter import irt  # noqa: E402
from iqmeter.irt import Z95, ItemParams, p_correct  # noqa: E402

THETAS = [-2.0, -1.0, 0.0, 1.0, 2.0]

# Samenstelling doelbank (aanbeveling voor checkpoint 3): gokkans per domein
GUESS = {
    "vloeibaar": [0.0, 1 / 8],     # reeksen open, matrices 8 opties
    "verbaal": [1 / 5],
    "ruimtelijk": [1 / 4, 1 / 6],
    "kwantitatief": [0.0],
    "werkgeheugen": [0.0],
    "snelheid": [0.0],
}


def synthetic_bank(rng: random.Random, per_domain: int = 100) -> list[ItemParams]:
    items = []
    for d in DOMAINS:
        for k in range(per_domain):
            b = rng.uniform(-2.8, 2.8)
            a = rng.uniform(0.8, 2.0)
            c = rng.choice(GUESS[d])
            items.append(ItemParams(f"S-{d[:2]}-{k:03d}", d, round(a, 2), round(b, 2), round(c, 4)))
    return items


def load_hand_bank() -> list[ItemParams]:
    from iqmeter.bank import load_items
    path = os.path.join(os.path.dirname(__file__), "..", "data", "vragen", "handvragen.json")
    return [q.params for q in load_items(path)]


def by_domain(items, seen):
    out = {d: [] for d in DOMAINS}
    for it in items:
        if it.id not in seen:
            out[it.domain].append(it)
    return out


def run_session(rng, bank, true_params, theta, seen, start=0.0, rule=None):
    """Eén adaptieve sessie. true_params: id -> ItemParams met de WARE parameters."""
    cs = CatSession(start_theta=start, start_speed=start, rule=rule or StopRule())
    pool = by_domain(bank, seen)
    while True:
        item, reason = cs.next(pool)
        if item is None:
            break
        pool[item.domain].remove(item)
        seen.add(item.id)
        tp = true_params.get(item.id, item) if true_params else item
        ok = rng.random() < p_correct(theta, tp.a, tp.b, tp.c)
        cs.record(item, ok)
    return score_session(cs.responses), reason


def summarize(rows):
    """rows: list of (true, est, se, n, extra) -> statistieken."""
    errs = [e - t for t, e, s, n, _ in rows]
    cover = [abs(e - t) <= Z95 * s for t, e, s, n, _ in rows]
    return {
        "n": len(rows),
        "bias": statistics.fmean(errs),
        "rmse": math.sqrt(statistics.fmean([x * x for x in errs])),
        "dekking95": statistics.fmean(cover),
        "gem_se": statistics.fmean([s for _, _, s, _, _ in rows]),
        "gem_vragen": statistics.fmean([n for _, _, _, n, _ in rows]),
    }


def scenario_single(rng, reps, bank_fn, perturb=False, label="", rule=None):
    res = {}
    stops = {}
    dom_cover = {d: [] for d in DOMAINS}
    for th in THETAS:
        rows = []
        for _ in range(reps):
            bank = bank_fn()
            true = None
            if perturb:
                true = {it.id: ItemParams(it.id, it.domain, it.a * math.exp(rng.gauss(0, 0.25)), it.b + rng.gauss(0, 0.5), it.c) for it in bank}
            sc, reason = run_session(rng, bank, true, th, set(), rule=rule)
            rows.append((th, sc.theta, sc.se, sc.n_items, reason))
            stops[reason] = stops.get(reason, 0) + 1
            for d, (dt, dse, _) in sc.domains.items():
                dom_cover[d].append((abs(dt - th) <= Z95 * dse, dse))
        res[th] = summarize(rows)
    res["stopredenen"] = stops
    res["domeinen"] = {d: {"dekking95": statistics.fmean([c for c, _ in v]), "gem_se": statistics.fmean([s for _, s in v])} for d, v in dom_cover.items() if v}
    return res


def practice_gain(k: int) -> float:
    """Gesimuleerd oefeneffect in SD: sessie 1: 0, 2: +0,13, 3 en later: +0,26."""
    return {1: 0.0, 2: 0.13}.get(k, 0.26)


def scenario_weekly(rng, persons, n_sessions=8, with_practice=True):
    out = {}
    false_trend = 0
    trend_n = 0
    for th in THETAS:
        rows_plateau = []   # t.o.v. geoefend niveau (theta + 0,26)
        rows_naive = []     # naief: 1/SE^2-gewichten op de posterior-schattingen, geen prior-correctie, geen inloop
        rows_after3 = []
        se_sessions = []
        for _ in range(persons):
            bank = synthetic_bank(rng)
            seen = set()
            pts = []
            start = 0.0
            for k in range(1, n_sessions + 1):
                true_k = th + (practice_gain(k) if with_practice else 0.0)
                sc, _ = run_session(rng, bank, None, true_k, seen, start=start)
                pts.append(agg.SessionPoint(sc.theta, sc.se, weeks_ago=n_sessions - k, week_t=k, index=k))
                se_sessions.append(sc.se)
                a = agg.aggregate(pts)
                start = a.theta
                if k == 3:
                    target = th + (0.26 if with_practice else 0.0)
                    rows_after3.append((target, a.theta, a.se, k, None))
            a = agg.aggregate(pts)
            target = th + (0.26 if with_practice else 0.0)
            rows_plateau.append((target, a.theta, a.se, n_sessions, None))
            wn = [1 / p.se ** 2 for p in pts]
            rows_naive.append((target, sum(w * p.theta for w, p in zip(wn, pts)) / sum(wn), (1 / sum(wn)) ** 0.5, n_sessions, None))
            # trend over sessies 4..8 (ware score constant) = vals-positief-test
            a_post = agg.aggregate([agg.SessionPoint(p.theta, p.se, p.weeks_ago, p.week_t, p.index + 10) for p in pts[3:]])
            trend_n += 1
            false_trend += 1 if a_post.trend_significant else 0
        out[th] = {
            "na_8_sessies": summarize(rows_plateau),
            "na_3_sessies": summarize(rows_after3),
            "naief_na_8": summarize(rows_naive),
            "gem_se_per_sessie": statistics.fmean(se_sessions),
        }
    out["vals_positieve_trend_sessie4_8"] = false_trend / trend_n
    return out


def scenario_extremes(rng, reps):
    out = {}
    for th in [-3.5, 3.5]:
        rows, flags, widths = [], 0, []
        for _ in range(reps):
            sc, _ = run_session(rng, synthetic_bank(rng), None, th, set())
            rows.append((th, sc.theta, sc.se, sc.n_items, None))
            flags += 1 if (sc.all_correct or sc.all_wrong) else 0
            widths.append(2 * Z95 * sc.se * 15)
        s = summarize(rows)
        s["vlag_alles_goed_of_fout"] = flags / reps
        s["gem_intervalbreedte_iq"] = statistics.fmean(widths)
        s["max_abs_schatting"] = max(abs(r[1]) for r in rows)
        out[th] = s
    return out


def scenario_population(rng, n):
    rows = []
    for _ in range(n):
        th = rng.gauss(0, 1)
        sc, _ = run_session(rng, synthetic_bank(rng), None, th, set())
        rows.append((th, sc.theta, sc.se, sc.n_items, None))
    s = summarize(rows)
    t = [r[0] for r in rows]
    e = [r[1] for r in rows]
    s["correlatie"] = statistics.correlation(t, e)
    return s


def fmt_table(res, title):
    lines = [f"### {title}", "", "| θ waar | bias θ | RMSE θ | dekking 95% | gem. SE | gem. IQ-interval (±) | gem. vragen |", "|---|---|---|---|---|---|---|"]
    for th in THETAS:
        r = res[th]
        lines.append(f"| {th:+.1f} | {r['bias']:+.3f} | {r['rmse']:.3f} | {r['dekking95']*100:.1f}% | {r['gem_se']:.3f} | ±{Z95*r['gem_se']*15:.1f} | {r['gem_vragen']:.1f} |")
    return "\n".join(lines)


def verdict(res):
    ok_bias = all(abs(res[t]["bias"]) <= 0.2 for t in THETAS)
    ok_cov = all(0.93 <= res[t]["dekking95"] <= 0.97 for t in THETAS)
    return ok_bias, ok_cov


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=500)
    ap.add_argument("--persons", type=int, default=150)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "docs"))
    ap.add_argument("--skip-hand", action="store_true")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    t0 = time.time()
    results = {"seed": args.seed, "reps": args.reps, "persons": args.persons}

    fixed_bank = synthetic_bank(random.Random(args.seed + 1))
    results["A"] = scenario_single(rng, args.reps, lambda: fixed_bank)
    results["A24"] = scenario_single(rng, args.reps, lambda: fixed_bank, rule=StopRule(min_items=24, target_items=24))
    print("A klaar", round(time.time() - t0), "s", file=sys.stderr)
    if not args.skip_hand:
        hand = load_hand_bank()
        results["B"] = scenario_single(rng, args.reps, lambda: hand)
        print("B klaar", round(time.time() - t0), "s", file=sys.stderr)
    results["C"] = scenario_single(rng, args.reps, lambda: fixed_bank, perturb=True)
    print("C klaar", round(time.time() - t0), "s", file=sys.stderr)
    results["D"] = scenario_weekly(rng, args.persons, with_practice=True)
    results["D0"] = scenario_weekly(rng, max(args.persons // 2, 20), with_practice=False)
    print("D klaar", round(time.time() - t0), "s", file=sys.stderr)
    results["E"] = scenario_extremes(rng, max(args.reps // 2, 50))
    results["F"] = scenario_population(rng, args.reps * 2)
    results["duur_s"] = round(time.time() - t0, 1)

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "simulatie-checkpoint2.json"), "w") as f:
        json.dump(results, f, indent=1, default=str)
    md = render_md(results)
    with open(os.path.join(args.out, "simulatie-checkpoint2.md"), "w") as f:
        f.write(md)
    print(md)


def render_md(R):
    out = ["# Checkpoint 2 — simulatie-validatie meetmodel", "",
           f"Seed {R['seed']}, {R['reps']} virtuele testpersonen per θ (scenario A–C), {R['persons']} personen × 8 weken (D). Rekentijd {R['duur_s']} s.",
           "Eis (spec 9): schatting gemiddeld binnen ±0,2 θ van de waarheid én 95%-interval dekt de waarheid in ±95% van de simulaties.",
           "Getoetst als: |bias| ≤ 0,20 en dekking tussen 93% en 97% bij elke θ.",
           f"Configuratie: 2PL met vaste gokkans c = 1/opties, EAP met prior N(0; {irt.PRIOR_SD}²), vaste sessielengte, inloop-SD {agg.INLOOP_SD}, drift {agg.DRIFT_SD_PER_YEAR}/jaar.", ""]
    for key, title in [("A", "A. Modelconform, synthetische bank 600 vragen, 1 sessie, vaste lengte 36"),
                       ("A24", "A24. Idem, korte sessie (vaste lengte 24, ±15 min)"),
                       ("B", "B. Huidige prototypebank: 30 handvragen (5 per domein), 1 sessie"),
                       ("C", "C. Moeilijkheid/discriminatie fout geschat (b ± 0,5 SD, a × e^N(0;0,25)), 600-bank")]:
        if key not in R:
            continue
        r = R[key]
        b, c = verdict(r)
        out += [fmt_table(r, title), "", f"Bias-eis: **{'GESLAAGD' if b else 'NIET GEHAALD'}** · Dekkingseis: **{'GESLAAGD' if c else 'NIET GEHAALD'}**",
                f"Stopredenen: {r['stopredenen']}", "", "Per domein (één sessie):", "", "| domein | dekking 95% | gem. SE | IQ-interval (±) |", "|---|---|---|---|"]
        for d, v in r["domeinen"].items():
            out.append(f"| {d} | {v['dekking95']*100:.1f}% | {v['gem_se']:.3f} | ±{Z95*v['gem_se']*15:.1f} |")
        out.append("")
    for key, title in [("D", "D. Wekelijks gemiddelde, 8 sessies, met oefeneffect (+0,13 / +0,26 SD), waarheid = geoefend niveau"),
                       ("D0", "D0. Wekelijks gemiddelde, 8 sessies, zonder oefeneffect")]:
        r = R[key]
        out += [f"### {title}", "", "| θ waar | bias na 3 | dekking na 3 | ± IQ na 3 | bias na 8 | dekking na 8 | ± IQ na 8 | gem. SE per sessie |", "|---|---|---|---|---|---|---|---|"]
        for th in THETAS:
            a3, a8 = r[th]["na_3_sessies"], r[th]["na_8_sessies"]
            out.append(f"| {th:+.1f} | {a3['bias']:+.3f} | {a3['dekking95']*100:.1f}% | ±{Z95*a3['gem_se']*15:.1f} | {a8['bias']:+.3f} | {a8['dekking95']*100:.1f}% | ±{Z95*a8['gem_se']*15:.1f} | {r[th]['gem_se_per_sessie']:.3f} |")
        out.append("")
        out.append("Ter vergelijking, naïef gemiddelde (1/SE²-gewichten op de sessieschattingen, zonder prior-correctie en zonder inloopweging), na 8 sessies:")
        out.append("")
        out.append(" · ".join(f"θ {th:+.0f}: bias {r[th]['naief_na_8']['bias']:+.3f}, dekking {r[th]['naief_na_8']['dekking95']*100:.0f}%" for th in THETAS))
        out += ["", f"Vals-positieve trend (ware score constant, sessie 4–8): {r['vals_positieve_trend_sessie4_8']*100:.1f}% (verwacht ±5%).", ""]
    out += ["### E. Extremen (regel 8.10)", "", "| θ waar | gem. schatting | max |schatting| | gem. intervalbreedte IQ | vlag alles goed/fout |", "|---|---|---|---|---|"]
    for th, r in R["E"].items():
        out.append(f"| {float(th):+.1f} | {float(th)+r['bias']:+.2f} | {r['max_abs_schatting']:.2f} | {r['gem_intervalbreedte_iq']:.1f} | {r['vlag_alles_goed_of_fout']*100:.0f}% |")
    F = R["F"]
    out += ["", "### F. Populatie θ ~ N(0,1), 1 sessie, 600-bank", "",
            f"bias {F['bias']:+.3f} · RMSE {F['rmse']:.3f} · dekking {F['dekking95']*100:.1f}% · correlatie waar/geschat {F['correlatie']:.3f} · gem. SE {F['gem_se']:.3f} · gem. vragen {F['gem_vragen']:.1f}", ""]
    return "\n".join(out)


if __name__ == "__main__":
    main()
