"""Van sessies naar een lopend resultaat (spec 5.3).

Keuzes (docs/meetmodel.md):
1. Precisie-gewicht w_i = 1 / SE_eff,i^2.
2. Elke sessieschatting bevat al de prior N(0,1). Om die niet bij elke sessie
   opnieuw mee te tellen, wordt per sessie de prior er (normaal-benadering)
   uitgehaald en één keer op het geheel toegepast:
       prec_lik = 1/SE^2 - 1/prior_sd^2      (ondergrens 0,001)
       mean_lik = (theta/SE^2) / prec_lik
   Gecombineerd: prec = 1/prior_sd^2 + sum(w_i), mean = sum(w_i * mean_lik_i)/prec.
3. Inloopfase (oefeneffect): geen bias aftrekken (dat zou de score stiekem
   bijstellen), wel extra variantie: SD 0,26 / 0,20 / 0,13 voor sessie 1/2/3.
   0,26 = verwachte totale winst in SD (Hausknecht e.a. 2007), afnemend
   naarmate de sessie dichter bij het plateau ligt (Scharfen e.a. 2018).
4. "Recente metingen wegen zwaarder" (doel 3): oudere sessies krijgen extra
   variantie voor mogelijke echte verandering sindsdien, random walk met
   SD 0,15 theta per jaar (volwassen IQ is stabiel; dit is klein).
5. Trend: gewogen lineaire regressie (gewicht 1/(SE^2+inloop^2)) van theta op
   tijd in weken; alleen "verdedigbaar" als >= 4 sessies en |helling| > 1,96 SE.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import irt
from .irt import Z95

INLOOP_SD = {1: 0.26, 2: 0.20, 3: 0.13}
INLOOP_SESSIONS = 3
DRIFT_SD_PER_YEAR = 0.15
MIN_PREC_LIK = 1e-3


@dataclass
class SessionPoint:
    theta: float
    se: float
    weeks_ago: float = 0.0   # leeftijd van de sessie t.o.v. nu, in weken
    week_t: float = 0.0      # tijdstip in weken (voor trend)
    index: int = 1           # 1-based volgnummer van de weeksessie
    prior_sd: float | None = None   # None = irt.PRIOR_SD


@dataclass
class Aggregate:
    theta: float
    se: float
    n_sessions: int
    weights: list[float]
    trend_slope: float | None       # theta per week
    trend_se: float | None
    trend_significant: bool
    trend_reason: str


def deprior(theta: float, se: float, prior_sd: float | None = None) -> tuple[float, float]:
    """(mean_lik, var_lik) uit een EAP-schatting met normale prior rond 0."""
    prior_sd = irt.PRIOR_SD if prior_sd is None else prior_sd
    prec_post = 1.0 / (se * se)
    prec_lik = max(prec_post - 1.0 / (prior_sd * prior_sd), MIN_PREC_LIK)
    mean_lik = (theta * prec_post) / prec_lik
    return mean_lik, 1.0 / prec_lik


def inloop_var(index: int) -> float:
    return INLOOP_SD.get(index, 0.0) ** 2


def effective(p: SessionPoint, with_drift: bool = True) -> tuple[float, float]:
    m, v = deprior(p.theta, p.se, p.prior_sd)
    v += inloop_var(p.index)
    if with_drift:
        v += (DRIFT_SD_PER_YEAR ** 2) * max(p.weeks_ago, 0.0) / 52.0
    return m, v


def combine(points: list[SessionPoint], prior_sd: float | None = None, with_drift: bool = True) -> tuple[float, float, list[float]]:
    prior_sd = irt.PRIOR_SD if prior_sd is None else prior_sd
    prec = 1.0 / (prior_sd * prior_sd)
    num = 0.0
    ws = []
    for p in points:
        m, v = effective(p, with_drift)
        w = 1.0 / v
        ws.append(w)
        prec += w
        num += w * m
    return num / prec, math.sqrt(1.0 / prec), ws


def trend(points: list[SessionPoint]) -> tuple[float | None, float | None, bool, str]:
    if len(points) < 4:
        return None, None, False, "te_weinig_sessies"
    xs = [p.week_t for p in points]
    if max(xs) - min(xs) < 1e-9:
        return None, None, False, "geen_tijdsspreiding"
    ws, ys = [], []
    for p in points:
        # trend op de gemeten scores (posterior), met inloop-variantie
        ws.append(1.0 / (p.se ** 2 + inloop_var(p.index)))
        ys.append(p.theta)
    sw = sum(ws)
    xm = sum(w * x for w, x in zip(ws, xs)) / sw
    ym = sum(w * y for w, y in zip(ws, ys)) / sw
    sxx = sum(w * (x - xm) ** 2 for w, x in zip(ws, xs))
    sxy = sum(w * (x - xm) * (y - ym) for w, x, y in zip(ws, xs, ys))
    slope = sxy / sxx
    se_slope = math.sqrt(1.0 / sxx)
    sig = abs(slope) > Z95 * se_slope
    return slope, se_slope, sig, ("stijgend" if slope > 0 else "dalend") if sig else "stabiel_binnen_meetfout"


def aggregate(points: list[SessionPoint]) -> Aggregate:
    theta, se, ws = combine(points)
    slope, sse, sig, reason = trend(points)
    return Aggregate(theta, se, len(points), ws, slope, sse, sig, reason)


def running(points: list[SessionPoint]) -> list[tuple[float, float]]:
    """Lopend gemiddelde na elke sessie (voor de grafieklijn), zonder drift."""
    out = []
    for k in range(1, len(points) + 1):
        th, se, _ = combine(points[:k], with_drift=False)
        out.append((th, se))
    return out


def domain_difference(theta_d: float, se_d: float, theta_tot: float, se_tot: float) -> tuple[bool, float]:
    """Is het verschil domein vs. totaal groter dan de onzekerheid (95%)?

    Naast de meetfout telt ook een mogelijke systematische misplaatsing van de
    vraagmoeilijkheid van dat domein mee (zelfde grootte als LEVEL_SD): zonder
    kalibratie weten we niet of de verbale vragen als groep even zwaar geschat zijn
    als de ruimtelijke."""
    from .onzekerheid import level_sd
    diff = theta_d - theta_tot
    return abs(diff) > Z95 * math.sqrt(se_d ** 2 + se_tot ** 2 + level_sd() ** 2), diff
