"""Turn the user's files into a valued portfolio."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from maratona import market
from maratona.method import Signal, bucket_of, position_signals
from maratona.models import Portfolio, Position, Profile


@dataclass
class Row:
    position: Position
    price: float
    value_eur: float
    cost_eur: float
    peak: float | None = None
    signals: list[Signal] = field(default_factory=list)

    @property
    def gain_pct(self) -> float:
        return (self.price / self.position.prezzo_carico - 1) * 100


@dataclass
class Snapshot:
    rows: list[Row]
    buckets_eur: dict[str, float]
    reserve_eur: float
    problems: list[str]
    complete: bool

    @property
    def investable_eur(self) -> float:
        return sum(self.buckets_eur.values())


def build(portfolio: Portfolio, profile: Profile, cfg: dict, today: date) -> Snapshot:
    rows, problems, fx, complete = [], [], {}, True
    for p in portfolio.posizioni:
        try:
            rows.append(_value(p, cfg, today, fx, problems))
        except market.MarketDataError as exc:
            complete = False
            problems.append(f"{p.id}: ESCLUSA dai totali, prezzo non disponibile ({exc})")

    buckets = {"liquidita": 0.0, "obbligazioni": 0.0, "azioni_etf": 0.0}
    for r in rows:
        buckets[bucket_of(r.position)] += r.value_eur
    liquid = portfolio.liquidita_eur + buckets["liquidita"]
    if liquid < profile.riserva_spese_eur:
        problems.append("Liquidità sotto la riserva spese: ricostituirla prima di investire")
    buckets["liquidita"] = max(0.0, liquid - profile.riserva_spese_eur)

    snap = Snapshot(rows, buckets, profile.riserva_spese_eur, problems, complete)
    for r in rows:
        weight = r.value_eur / snap.investable_eur * 100 if snap.investable_eur else 0.0
        r.signals = position_signals(r.position, r.price, r.peak, r.cost_eur, weight, cfg)
        if r.position.scadenza and 0 <= (r.position.scadenza - today).days <= 90:
            r.signals.append(Signal("nota", f"Scade il {r.position.scadenza}: pianificare"))
    return snap


def _value(p: Position, cfg: dict, today: date, fx: dict, problems: list[str]) -> Row:
    price, currency, peak = p.prezzo, p.valuta, None
    if p.ticker:
        try:
            price, currency = market.quote(p.ticker)
        except market.MarketDataError:
            if p.prezzo is None:
                raise
            problems.append(f"{p.id}: Yahoo non risponde, uso il prezzo manuale")
        else:
            if p.acquistato_il:
                try:
                    peak = market.peak_close(p.ticker, p.acquistato_il)
                except market.MarketDataError:
                    problems.append(f"{p.id}: storico non disponibile, bussola non calcolata")
            else:
                problems.append(f"{p.id}: manca acquistato_il, bussola take profit non calcolata")
    if price == p.prezzo and p.prezzo_del:
        age = (today - p.prezzo_del).days
        if age > cfg["prezzi_manuali_vecchi_dopo_giorni"]:
            problems.append(f"{p.id}: prezzo manuale vecchio di {age} giorni")
    if currency not in fx:
        fx[currency] = market.eur_per_unit(currency)
    unit = fx[currency] * (0.01 if p.classe == "obbligazione" else 1)
    return Row(p, price, p.quantita * price * unit, p.quantita * p.prezzo_carico * unit, peak)
