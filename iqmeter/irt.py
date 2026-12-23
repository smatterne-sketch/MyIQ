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
    sd_b: float = 0.0      # onzekerheid over b (aanname, zie onzekerheid.py)
    sd_loga: float = 0.0   # onzekerheid over log(a)


# Gauss-Hermite-knopen voor N(0,1): 5 voor b, 3 voor log(a)
_GH5 = [(-2.856970, 0.011257), (-1.355626, 0.222076), (0.0, 0.533333), (1.355626, 0.222076), (2.856970, 0.011257)]
_GH3 = [(-1.732051, 0.166667), (0.0, 0.666667), (1.732051, 0.166667)]


def p_item(theta: float, it: "ItemParams") -> float:
    """Verwachte responsfunctie (ERF; Lewis 1985, Mislevy, Wingersky & Sheehan 1994):
    P(juist | theta) gemiddeld over de onzekerheid van a en b. Zonder onzekerheid = gewone ICC."""
    if it.sd_b <= 0 and it.sd_loga <= 0:
        return p_correct(theta, it.a, it.b, it.c)
    nodes_b = _GH5 if it.sd_b > 0 else [(0.0, 1.0)]
    nodes_a = _GH3 if it.sd_loga > 0 else [(0.0, 1.0)]
    tot = 0.0
    for za, wa in nodes_a:
        a = it.a * math.exp(it.sd_loga * za)
        for zb, wb in nodes_b:
            tot += wa * wb * p_correct(theta, a, it.b + it.sd_b * zb, it.c)
    return tot


_sel_cache: dict[tuple, float] = {}


def effective_a(it: "ItemParams") -> float:
    """Effectieve discriminatie van de ERF: onzekerheid over b maakt de curve vlakker.
    Benadering logistisch*normaal (MacKay, 1992): a / sqrt(1 + pi*a²*sd_b²/8),
    gemiddeld over 3 knopen voor log(a)."""
    key = (it.a, it.sd_b, it.sd_loga)
    v = _sel_cache.get(key)
    if v is None:
        nodes_a = _GH3 if it.sd_loga > 0 else [(0.0, 1.0)]
        v = 0.0
        for za, wa in nodes_a:
            a = it.a * math.exp(it.sd_loga * za)
            v += wa * a / math.sqrt(1.0 + math.pi * a * a * it.sd_b * it.sd_b / 8.0)
        _sel_cache[key] = v
    return v


def information_item(theta: float, it: "ItemParams") -> float:
    """Fisher-informatie voor de vraagkeuze; bij onzekere parameters op basis van de
    (benaderde) ERF. Onzekere vragen 'verdienen' zo minder informatie, wat het
    kapitaliseren op overschatte discriminatie dempt (van der Linden & Glas, 2000)."""
    if it.sd_b <= 0 and it.sd_loga <= 0:
        return information(theta, it.a, it.b, it.c)
    return information(theta, effective_a(it), it.b, it.c)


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


def _loglik_vectors(it: ItemParams) -> tuple[list[float], list[float]]:
    key = (it.a, it.b, it.c, it.sd_b, it.sd_loga)
    v = _loglik_cache.get(key)
    if v is None:
        lp, lq = [], []
        for t in GRID:
            p = min(max(p_item(t, it), 1e-12), 1 - 1e-12)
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
        lp, lq = _loglik_vectors(item)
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
