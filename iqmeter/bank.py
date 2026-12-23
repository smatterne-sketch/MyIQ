"""Vraagbank: laden, valideren en client-veilige weergave van vragen."""
from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass

from .engine import DOMAINS
from .irt import ItemParams
from .onzekerheid import voor_bron

COUNTDOWN_MS = 3000   # "Let op... 3, 2, 1" voor een reeks begint

REQUIRED = ["id", "domein", "type", "a", "b", "tijdslimiet_s", "geschatte_tijd_s", "taalgebonden", "bron", "versie", "status", "inhoud", "sleutel"]


@dataclass
class Question:
    raw: dict

    @property
    def id(self) -> str:
        return self.raw["id"]

    @property
    def domain(self) -> str:
        return self.raw["domein"]

    @property
    def guess(self) -> float:
        """Vaste gokkans c: 1/aantal opties bij meerkeuze, 0 bij open antwoord."""
        inh = self.raw["inhoud"]
        if inh["antwoordvorm"] == "keuze":
            return round(1.0 / len(inh["opties"]), 4)
        return 0.0

    @property
    def params(self) -> ItemParams:
        sb, sa = voor_bron(self.raw.get("bron"))
        return ItemParams(self.id, self.domain, float(self.raw["a"]), float(self.raw["b"]), self.guess, sb, sa)

    def presentation_ms(self) -> int:
        """Duur van aftellen + tonen van de reeks (werkgeheugen); telt niet als antwoordtijd."""
        p = self.raw["inhoud"].get("presentatie")
        if not p:
            return 0
        return COUNTDOWN_MS + len(p["reeks"]) * (p["ms_per_teken"] + p.get("pauze_ms", 0))

    def client_view(self) -> dict:
        """Wat de browser te zien krijgt: NOOIT de sleutel of uitleg."""
        return {
            "id": self.id,
            "domein": self.domain,
            "type": self.raw["type"],
            "tijdslimiet_s": self.raw["tijdslimiet_s"],
            "taalgebonden": self.raw["taalgebonden"],
            "inhoud": self.raw["inhoud"],
        }

    def is_correct(self, answer) -> bool:
        key = self.raw["sleutel"]["juist"]
        if answer is None:
            return False
        if self.raw["inhoud"]["antwoordvorm"] == "keuze":
            try:
                return int(answer) == int(key)
            except (TypeError, ValueError):
                return False
        return normalize(answer) == normalize(key)


def normalize(s) -> str:
    s = unicodedata.normalize("NFKC", str(s)).upper()
    s = s.replace(",", ".")
    s = "".join(ch for ch in s if not ch.isspace())
    if s.replace(".", "", 1).lstrip("-").isdigit() and "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def validate_question(q: dict) -> list[str]:
    errs = [f"veld ontbreekt: {k}" for k in REQUIRED if k not in q]
    if errs:
        return errs
    if q["domein"] not in DOMAINS:
        errs.append("onbekend domein")
    if not (-3 <= float(q["b"]) <= 3):
        errs.append("b buiten [-3, 3]")
    if not (0.5 <= float(q["a"]) <= 2.5):
        errs.append("a buiten [0,5; 2,5]")
    inh = q["inhoud"]
    if inh.get("antwoordvorm") == "keuze":
        opts = inh.get("opties") or []
        if len(opts) < 2:
            errs.append("te weinig opties")
        j = q["sleutel"].get("juist")
        if not isinstance(j, int) or not (0 <= j < len(opts)):
            errs.append("juist-index ongeldig")
        if not inh.get("opties_zijn_figuren") and len(set(map(str, opts))) != len(opts):
            errs.append("dubbele opties")
    elif inh.get("antwoordvorm") in ("getal", "tekst"):
        if not str(q["sleutel"].get("juist", "")).strip():
            errs.append("leeg antwoord")
    else:
        errs.append("onbekende antwoordvorm")
    if q["status"] not in ("actief", "gepauzeerd", "afgekeurd"):
        errs.append("ongeldige status")
    return errs


def load_items(path: str) -> list[Question]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    out = []
    for q in data["vragen"]:
        errs = validate_question(q)
        if errs:
            raise ValueError(f"{q.get('id')}: {'; '.join(errs)}")
        out.append(Question(q))
    return out
