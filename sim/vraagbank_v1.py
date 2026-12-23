"""Checkpoint 3: simulatie met de ECHTE vraagbank v1 (handvragen + gegenereerd).

1. Eén sessie per θ: bias, dekking (meet- en niveau-interval), marge.
   Ware parameters = aangenomen + fout volgens onzekerheid.py (handmatig 0,7/0,3, generator 0,5/0,25)
   + systematische verschuiving ~ N(0; 0,33).
2. Eén jaar wekelijks (52 sessies) per persoon: precisie per sessie over het jaar heen en
   het moment waarop een domein opraakt (nooit herhalen).

Gebruik: python3 sim/vraagbank_v1.py [reps] [personen]
"""
import dataclasses
import glob
import math
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
import simulate as S  # noqa: E402
from iqmeter import onzekerheid  # noqa: E402
from iqmeter.bank import load_items  # noqa: E402
from iqmeter.engine import DOMAINS  # noqa: E402
from iqmeter.irt import Z95  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def bank():
    items = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "vragen", "*.json"))):
        items += [q.params for q in load_items(p) if q.raw["status"] == "actief"]
    return items


def truth(rng, items, delta):
    return {it.id: dataclasses.replace(it, a=it.a * math.exp(rng.gauss(0, it.sd_loga)), b=it.b + rng.gauss(0, it.sd_b) + delta, sd_b=0.0, sd_loga=0.0)
            for it in items}


def single(rng, items, reps):
    rows = []
    for th in [-2.0, -1.0, 0.0, 1.0, 2.0]:
        rel, absl, err, se = [], [], [], []
        for _ in range(reps):
            delta = rng.gauss(0, onzekerheid.LEVEL_SD)
            sc, _ = S.run_session(rng, items, truth(rng, items, delta), th, set())
            rel.append(abs(sc.theta - (th - delta)) <= Z95 * sc.se)
            absl.append(abs(sc.theta - th) <= Z95 * math.sqrt(sc.se ** 2 + onzekerheid.LEVEL_SD ** 2))
            err.append(sc.theta - (th - delta))
            se.append(sc.se)
        rows.append(f"| {th:+.0f} | {statistics.fmean(err):+.3f} | {statistics.fmean(rel)*100:.1f}% | {statistics.fmean(absl)*100:.1f}% | ±{Z95*statistics.fmean(se)*15:.1f} |")
    return rows


def year(rng, items, persons, weeks=52):
    out = []
    for th in [-1.0, 0.0, 1.0, 2.0]:
        se_by_week = {w: [] for w in (1, 13, 26, 39, 52)}
        exhausted = []
        for _ in range(persons):
            tp = truth(rng, items, rng.gauss(0, onzekerheid.LEVEL_SD))
            seen, start = set(), 0.0
            first_short = None
            for w in range(1, weeks + 1):
                sc, reason = S.run_session(rng, items, tp, th, seen, start=start)
                start = sc.theta
                if w in se_by_week:
                    se_by_week[w].append(sc.se)
                if reason == "bank_uitgeput" or min(sc.domains.get(d, (0, 0, 0))[2] for d in DOMAINS) < 6:
                    first_short = first_short or w
            exhausted.append(first_short)
        se_txt = " | ".join(f"±{Z95*statistics.fmean(v)*15:.1f}" for v in se_by_week.values())
        ex = [e for e in exhausted if e]
        out.append(f"| {th:+.0f} | {se_txt} | {('week ' + str(min(ex))) if ex else 'niet binnen 52 weken'} |")
    return out


if __name__ == "__main__":
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    persons = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    rng = random.Random(2027)
    items = bank()
    per = {d: sum(1 for i in items if i.domain == d) for d in DOMAINS}
    print("# Checkpoint 3 — simulatie met vraagbank v1\n")
    print(f"Vraagbank: {len(items)} vragen {per}. {reps} runs per θ; {persons} personen × 52 weken per θ.\n")
    print("## 1. Eén weeksessie (36 vragen)\n")
    print("| θ | bias (relatief) | dekking meetmarge | dekking 95%-niveau-interval | gem. meetmarge (IQ) |")
    print("|---|---|---|---|---|")
    for r in single(rng, items, reps):
        print(r, flush=True)
    print("\n## 2. Eén jaar wekelijks: meetmarge per sessie en eerste sessie met tekort in een domein\n")
    print("| θ | week 1 | week 13 | week 26 | week 39 | week 52 | eerste tekort |")
    print("|---|---|---|---|---|---|---|")
    for r in year(rng, items, persons):
        print(r, flush=True)
