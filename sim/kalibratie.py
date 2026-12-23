"""Simulatie: houdt de 95%-claim stand als de vraagmoeilijkheid geschat is?

Ware parameters per vraag: b_waar = b_aangenomen + N(0, sd_b_waar) + delta,
a_waar = a * exp(N(0, sd_loga_waar)). delta = systematische verschuiving per
gesimuleerde vraagbank (alle vragen samen te licht/zwaar geschat).

Een persoon met vaardigheid theta lijkt dan op de aangenomen schaal op theta - delta.
- Meetinterval (theta_hat ± 1,96·SE) moet theta - delta dekken (relatief niveau, trend).
- Niveau-interval (± 1,96·sqrt(SE² + LEVEL_SD²)) moet theta dekken (absoluut niveau).

Gebruik: python3 sim/kalibratie.py [reps] [personen]
"""
import dataclasses
import math
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
import simulate as S  # noqa: E402
from iqmeter import aggregate as agg, onzekerheid  # noqa: E402
from iqmeter.irt import Z95  # noqa: E402

THETAS = [-2.0, -1.0, 0.0, 1.0, 2.0]


def make_bank(seed, sd_b_aangenomen, sd_a_aangenomen):
    bank = S.synthetic_bank(random.Random(seed))
    return [dataclasses.replace(it, sd_b=sd_b_aangenomen, sd_loga=sd_a_aangenomen) for it in bank]


def true_params(rng, bank, sd_b, sd_a, delta):
    return {it.id: dataclasses.replace(it, a=it.a * math.exp(rng.gauss(0, sd_a)), b=it.b + rng.gauss(0, sd_b) + delta, sd_b=0.0, sd_loga=0.0)
            for it in bank}


def single(rng, reps, aangenomen, waar, level_sd_waar, seed0=500):
    out = {}
    for th in THETAS:
        rel, absl, errs, ses = [], [], [], []
        for r in range(reps):
            bank = make_bank(seed0, *aangenomen)
            delta = rng.gauss(0, level_sd_waar) if level_sd_waar else 0.0
            tp = true_params(rng, bank, *waar, delta)
            sc, _ = S.run_session(rng, bank, tp, th, set())
            rel.append(abs(sc.theta - (th - delta)) <= Z95 * sc.se)
            absl.append(abs(sc.theta - th) <= Z95 * math.sqrt(sc.se ** 2 + onzekerheid.LEVEL_SD ** 2))
            errs.append(sc.theta - (th - delta))
            ses.append(sc.se)
        out[th] = {"bias": statistics.fmean(errs), "dekking_meet": statistics.fmean(rel), "dekking_niveau": statistics.fmean(absl),
                   "se": statistics.fmean(ses)}
    return out


def weekly(rng, persons, aangenomen, waar, level_sd_waar, n_sessions=8):
    out = {}
    for th in THETAS:
        rel, absl, ses, errs = [], [], [], []
        for p in range(persons):
            bank = make_bank(900, *aangenomen)
            delta = rng.gauss(0, level_sd_waar)
            tp = true_params(rng, bank, *waar, delta)
            seen, pts, start = set(), [], 0.0
            for k in range(1, n_sessions + 1):
                sc, _ = S.run_session(rng, bank, tp, th, seen, start=start)
                pts.append(agg.SessionPoint(sc.theta, sc.se, weeks_ago=n_sessions - k, week_t=k, index=k + 3))  # geen inloop: zuiver kalibratie-effect
                start = sc.theta
            a = agg.aggregate(pts)
            errs.append(a.theta - (th - delta))
            rel.append(abs(a.theta - (th - delta)) <= Z95 * a.se)
            absl.append(abs(a.theta - th) <= Z95 * math.sqrt(a.se ** 2 + onzekerheid.LEVEL_SD ** 2))
            ses.append(a.se)
        out[th] = {"bias": statistics.fmean(errs), "dekking_meet": statistics.fmean(rel), "dekking_niveau": statistics.fmean(absl), "se": statistics.fmean(ses)}
    return out


def row(name, r):
    cells = " | ".join(f"{r[t]['dekking_meet']*100:.0f}% / {r[t]['dekking_niveau']*100:.0f}% / ±{Z95*r[t]['se']*15:.1f}" for t in THETAS)
    worst = min(min(r[t]["dekking_meet"] for t in THETAS), min(r[t]["dekking_niveau"] for t in THETAS))
    bias = max(abs(r[t]["bias"]) for t in THETAS)
    return f"| {name} | {cells} | {bias:.2f} | {worst*100:.0f}% |"


if __name__ == "__main__":
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    persons = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    rng = random.Random(77)
    print("Cel = dekking meetinterval / dekking niveau-interval / gem. meetmarge (IQ). Systematische verschuiving waar ~ N(0; 0,33).")
    print()
    print("| scenario (1 sessie, 36 vragen) | θ −2 | −1 | 0 | +1 | +2 | max bias | slechtste dekking |")
    print("|---|---|---|---|---|---|---|---|")
    cases = [
        ("Oud: geen ERF, ware fout b 0,7 / log a 0,3", (0.0, 0.0), (0.7, 0.3)),
        ("ERF 0,7/0,3, ware fout 0,7/0,3 (juist ingeschat)", (0.7, 0.3), (0.7, 0.3)),
        ("ERF 0,7/0,3, ware fout 0,5/0,2 (te voorzichtig)", (0.7, 0.3), (0.5, 0.2)),
        ("ERF 0,7/0,3, ware fout 0,9/0,4 (onderschat)", (0.7, 0.3), (0.9, 0.4)),
        ("Generator: ERF 0,5/0,25, ware fout 0,5/0,25", (0.5, 0.25), (0.5, 0.25)),
    ]
    for name, aang, waar in cases:
        print(row(name, single(rng, reps, aang, waar, 0.33)), flush=True)
    print()
    print("| scenario (gemiddelde na 8 weken) | θ −2 | −1 | 0 | +1 | +2 | max bias | slechtste dekking |")
    print("|---|---|---|---|---|---|---|---|")
    for name, aang, waar in [cases[0], cases[1], cases[3]]:
        print(row(name, weekly(rng, persons, aang, waar, 0.33)), flush=True)
