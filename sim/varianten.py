"""Vergelijkt varianten (prior-SD x stopregel) voor checkpoint 2. Ondersteunend, niet in de app."""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
import simulate as S
from iqmeter import irt
from iqmeter.engine import StopRule

def run(prior, rule, reps, thetas=(-2.0, -1.0, 0.0, 1.0, 2.0), seed=11):
    irt.PRIOR_SD = prior
    rng = random.Random(seed)
    bank = S.synthetic_bank(random.Random(2027))
    out = {}
    for th in thetas:
        rows = []
        for _ in range(reps):
            sc, _ = S.run_session(rng, bank, None, th, set(), rule=rule)
            rows.append((th, sc.theta, sc.se, sc.n_items, None))
        out[th] = S.summarize(rows)
    return out

if __name__ == "__main__":
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    for prior in (1.0, 1.5, 2.0):
        for name, rule in (("SE<=0,30 na 24", StopRule(se_stop=0.30)), ("vast 36", StopRule())):
            r = run(prior, rule, reps)
            cells = " | ".join(f"{r[t]['bias']:+.2f} / {r[t]['dekking95']*100:.0f}% / ±{1.96*r[t]['gem_se']*15:.1f}" for t in r)
            print(f"| {prior} | {name} | {cells} | {sum(r[t]['gem_vragen'] for t in r)/len(r):.1f} |", flush=True)
