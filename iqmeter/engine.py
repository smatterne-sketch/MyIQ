"""Adaptieve sessielogica (spec 5.2): vraagkeuze, stopregel, sessiescore.

Puur (geen database): de app én de simulatie (sim/simulate.py) gebruiken
exact deze functies, zodat checkpoint 2 de echte code valideert.

Ontwerpkeuzes (zie docs/meetmodel.md):
- Inhoudsbalans in RONDES: elke ronde één vraag per domein, vaste volgorde.
  De stopregel wordt alleen aan het einde van een ronde getoetst, zodat
  elk domein altijd even vaak aan bod komt.
- Vraagkeuze: maximale Fisher-informatie bij de huidige theta, alleen uit
  nooit eerder geziene, actieve vragen.
- Selectie-theta gebruikt als prior N(start_theta, 1) met start_theta = vorige
  schatting (spec 5.2.1). De GERAPPORTEERDE schatting gebruikt altijd de vaste
  zwakke prior N(0; 1,5²), zodat sessies onafhankelijk blijven voor het gemiddelde.
- Stopregel: vaste lengte (standaard 36 = 6 rondes; 24 of 48 instelbaar).
- Verwerkingssnelheid telt NIET mee in de totaalscore (instelbaar via
  SPEED_IN_TOTAL) en wordt apart gerapporteerd: snelheid is geen intelligentie.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .irt import ItemParams, Posterior, information

DOMAINS = ["vloeibaar", "verbaal", "ruimtelijk", "kwantitatief", "werkgeheugen", "snelheid"]
DOMAIN_LABELS = {
    "vloeibaar": "Vloeibaar redeneren",
    "verbaal": "Verbaal begrip",
    "ruimtelijk": "Visueel-ruimtelijk",
    "kwantitatief": "Kwantitatief redeneren",
    "werkgeheugen": "Werkgeheugen",
    "snelheid": "Verwerkingssnelheid",
}
SPEED_DOMAIN = "snelheid"
SPEED_IN_TOTAL = False


def in_total(domain: str) -> bool:
    return SPEED_IN_TOTAL or domain != SPEED_DOMAIN


@dataclass
class StopRule:
    min_items: int = 24
    target_items: int = 36
    max_items: int = 48
    # Spec 5.2.4 noemt ook 'stop bij SE <= 0,30'. Checkpoint 2 toonde dat die vroege
    # stop de dekking aan de uiteinden onder 93% duwt; daarom standaard UIT (None).
    se_stop: float | None = None


@dataclass
class SessionScore:
    theta: float
    se: float
    n_items: int
    n_total_items: int
    speed: tuple[float, float] | None
    domains: dict[str, tuple[float, float, int]]
    all_correct: bool
    all_wrong: bool
    flags: list[str] = field(default_factory=list)


def next_domain(counts: dict[str, int], available: dict[str, int]) -> str | None:
    """Volgende domein binnen de ronde, of None als er niets meer beschikbaar is."""
    doms = [d for d in DOMAINS if available.get(d, 0) > 0]
    if not doms:
        return None
    low = min(counts.get(d, 0) for d in doms)
    for d in doms:
        if counts.get(d, 0) == low:
            return d
    return None


def round_complete(counts: dict[str, int], available: dict[str, int]) -> bool:
    doms = [d for d in DOMAINS if available.get(d, 0) > 0]
    if not doms:
        return True
    vals = {counts.get(d, 0) for d in doms}
    return len(vals) == 1


def should_stop(n_answered: int, se_total: float, counts: dict[str, int], available: dict[str, int], rule: StopRule) -> str | None:
    """Reden om te stoppen of None. Alleen op rondegrenzen (behalve bank leeg)."""
    if not any(available.get(d, 0) > 0 for d in DOMAINS):
        return "bank_uitgeput" if n_answered < rule.target_items else "doellengte"
    if not round_complete(counts, available) or n_answered == 0:
        return None
    if n_answered >= rule.max_items:
        return "maximum"
    if n_answered >= rule.target_items:
        return "doellengte"
    if rule.se_stop is not None and n_answered >= rule.min_items and se_total <= rule.se_stop:
        return "precisie_bereikt"
    return None


def select_item(candidates: list[ItemParams], theta: float) -> ItemParams | None:
    best, best_info = None, -1.0
    for it in candidates:
        info = information(theta, it.a, it.b, it.c)
        if info > best_info:
            best, best_info = it, info
    return best


class CatSession:
    """Houdt de toestand van één adaptieve sessie bij."""

    def __init__(self, start_theta: float = 0.0, start_speed: float = 0.0, rule: StopRule | None = None):
        self.rule = rule or StopRule()
        self.sel_total = Posterior(start_theta, 1.0)
        self.sel_speed = Posterior(start_speed, 1.0)
        self.rep_total = Posterior(0.0)
        self.responses: list[tuple[ItemParams, bool]] = []
        self.counts: dict[str, int] = {d: 0 for d in DOMAINS}

    def record(self, item: ItemParams, correct: bool) -> None:
        self.responses.append((item, correct))
        self.counts[item.domain] = self.counts.get(item.domain, 0) + 1
        if in_total(item.domain):
            self.sel_total.update(item, correct)
            self.rep_total.update(item, correct)
        if item.domain == SPEED_DOMAIN:
            self.sel_speed.update(item, correct)

    def reported(self) -> tuple[float, float]:
        return self.rep_total.estimate()

    def next(self, bank_by_domain: dict[str, list[ItemParams]]) -> tuple[ItemParams | None, str | None]:
        """Kies de volgende vraag uit (al gefilterde, ongeziene) kandidaten.

        Geeft (vraag, None) of (None, stopreden).
        """
        available = {d: len(bank_by_domain.get(d, [])) for d in DOMAINS}
        _, se = self.reported()
        reason = should_stop(len(self.responses), se, self.counts, available, self.rule)
        if reason:
            return None, reason
        dom = next_domain(self.counts, available)
        if dom is None:
            return None, "bank_uitgeput"
        post = self.sel_speed if dom == SPEED_DOMAIN and not SPEED_IN_TOTAL else self.sel_total
        theta, _ = post.estimate()
        return select_item(bank_by_domain[dom], theta), None


def score_session(responses: list[tuple[ItemParams, bool]]) -> SessionScore:
    """Eindscore van een sessie: totaal (prior N(0,1)), snelheid apart, per domein."""
    total = Posterior()
    per_dom: dict[str, Posterior] = {}
    per_cnt: dict[str, int] = {}
    n_tot = 0
    n_ok = 0
    for item, ok in responses:
        if in_total(item.domain):
            total.update(item, ok)
            n_tot += 1
            n_ok += 1 if ok else 0
        per_dom.setdefault(item.domain, Posterior()).update(item, ok)
        per_cnt[item.domain] = per_cnt.get(item.domain, 0) + 1
    theta, se = total.estimate()
    domains = {d: (*per_dom[d].estimate(), per_cnt[d]) for d in DOMAINS if d in per_dom}
    speed = domains[SPEED_DOMAIN][:2] if SPEED_DOMAIN in domains else None
    all_correct = n_tot > 0 and n_ok == n_tot
    all_wrong = n_tot > 0 and n_ok == 0
    flags = []
    if all_correct:
        flags.append("plafond")
    if all_wrong:
        flags.append("bodem")
    missing = [d for d in DOMAINS if d not in per_dom]
    if missing:
        flags.append("domeinen_ontbreken:" + ",".join(missing))
    return SessionScore(theta, se, len(responses), n_tot, speed, domains, all_correct, all_wrong, flags)
