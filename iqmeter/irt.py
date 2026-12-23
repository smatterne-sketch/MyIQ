"""Meetmodel: IRT met vaste gokkans-ondergrens, EAP-schatting op een rooster.

Modelkeuze (spec 5.1, gedocumenteerd in docs/meetmodel.md):
  P(correct | theta) = c + (1 - c) / (1 + exp(-a (theta - b)))
  - a (discriminatie) en b (moeilijkheid) per vraag: het 2PL-deel.
  - c is GEEN geschatte parameter maar vast: c = 1/aantal opties bij
    meerkeuze, c = 0 bij open antwoord (getal/letters intypen).
    Dat is de "3PL-variant met c = 1/aantal opties als ondergrens" uit de spec.
  - Geen schaalconstante D = 1,7: formule exact zoals in de spec.
  - IQ-schatting = 100 + 15 * theta.

Schatting: EAP (posterior-gemiddelde) met zwakke prior N(0; 1,5²) op een rooster
van -4 tot +4 (stap 0,05). EAP blijft eindig bij alles-goed/alles-fout
(spec 8.10). SE = posterior-standaarddeviatie.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

GRID_MIN, GRID_MAX, GRID_STEP = -4.0, 4.0, 0.05
GRID = [round(GRID_MIN + i * GRID_STEP, 10) for i in range(int(round((GRID_MAX - GRID_MIN) / GRID_STEP)) + 1)]
PRIOR_SD = 1.5   # zwakke prior N(0; 1,5^2): gekozen op basis van checkpoint 2 (docs/meetmodel.md)
Z95 = 1.959963984540054


@dataclass(frozen=True)
class ItemParams:
    id: str
    domain: str
    a: float
    b: float
    c: float = 0.0


def p_correct(theta: float, a: float, b: float, c: float = 0.0) -> float:
    x = -a * (theta - b)
    if x > 35:
        logistic = 0.0
    elif x < -35:
        logistic = 1.0
    else:
        logistic = 1.0 / (1.0 + math.exp(x))
    return c + (1.0 - c) * logistic


def information(theta: float, a: float, b: float, c: float = 0.0) -> float:
    """Fisher-informatie van een vraag bij theta (3PL-formule; c=0 geeft 2PL)."""
    p = p_correct(theta, a, b, c)
    if p <= 0.0 or p >= 1.0:
        return 0.0
    q = 1.0 - p
    return (a * a) * (q / p) * ((p - c) / (1.0 - c)) ** 2


_loglik_cache: dict[tuple, tuple[list[float], list[float]]] = {}


def _loglik_vectors(a: float, b: float, c: float) -> tuple[list[float], list[float]]:
    key = (a, b, c)
    v = _loglik_cache.get(key)
    if v is None:
        lp, lq = [], []
        for t in GRID:
            p = min(max(p_correct(t, a, b, c), 1e-12), 1 - 1e-12)
            lp.append(math.log(p))
            lq.append(math.log(1.0 - p))
        v = (lp, lq)
        if len(_loglik_cache) > 50000:
            _loglik_cache.clear()
        _loglik_cache[key] = v
    return v


class Posterior:
    """Log-posterior over het rooster; incrementeel bij te werken per antwoord."""

    __slots__ = ("logpost",)

    def __init__(self, prior_mean: float = 0.0, prior_sd: float | None = None):
        prior_sd = PRIOR_SD if prior_sd is None else prior_sd
        inv = 1.0 / (2.0 * prior_sd * prior_sd)
        self.logpost = [-(t - prior_mean) ** 2 * inv for t in GRID]

    def update(self, item: ItemParams, correct: bool) -> None:
        lp, lq = _loglik_vectors(item.a, item.b, item.c)
        vec = lp if correct else lq
        lpst = self.logpost
        for i in range(len(lpst)):
            lpst[i] += vec[i]

    def estimate(self) -> tuple[float, float]:
        """(EAP, posterior-SD)."""
        m = max(self.logpost)
        w = [math.exp(x - m) for x in self.logpost]
        s = sum(w)
        mean = sum(t * wi for t, wi in zip(GRID, w)) / s
        var = sum((t - mean) ** 2 * wi for t, wi in zip(GRID, w)) / s
        return mean, math.sqrt(max(var, 1e-12))


def eap(responses: list[tuple[ItemParams, bool]], prior_mean: float = 0.0, prior_sd: float | None = None) -> tuple[float, float]:
    post = Posterior(prior_mean, prior_sd)
    for item, correct in responses:
        post.update(item, correct)
    return post.estimate()


def to_iq(theta: float) -> float:
    return 100.0 + 15.0 * theta


def iq_interval(theta: float, se: float) -> tuple[int, int, int]:
    """(schatting, onder, boven) afgerond op hele IQ-punten, 95%-interval."""
    return (
        round(to_iq(theta)),
        round(to_iq(theta - Z95 * se)),
        round(to_iq(theta + Z95 * se)),
    )
