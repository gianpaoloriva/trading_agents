"""Fixed-rate and zero-coupon bond arithmetic. No floaters, linkers or callables."""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class BondResult:
    accrued: float
    dirty_price: float
    gross_yield: float
    net_yield: float
    macaulay: float
    modified_duration: float
    price_if_rates_up_1pt: float
    price_if_rates_down_1pt: float


def _months_before(maturity: date, months: int) -> date:
    total = maturity.year * 12 + maturity.month - 1 - months
    year, month = divmod(total, 12)
    last = calendar.monthrange(year, month + 1)[1]
    return date(year, month + 1, min(maturity.day, last))


def _coupon_dates(settlement: date, maturity: date, freq: int) -> tuple[date, list[date]]:
    """Previous coupon date and the future ones, ascending."""
    step, k, future = 12 // freq, 0, []
    while (d := _months_before(maturity, k * step)) > settlement:
        future.append(d)
        k += 1
    return d, sorted(future)


def _pv(flows: list[tuple[float, float]], y: float) -> float:
    return sum(cf / (1 + y) ** t for t, cf in flows)


def _solve_yield(flows: list[tuple[float, float]], price: float) -> float:
    lo, hi = -0.95, 10.0
    if not _pv(flows, hi) <= price <= _pv(flows, lo):
        raise ValueError("Rendimento fuori scala: controlla prezzo, cedola e scadenza")
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _pv(flows, mid) > price else (lo, mid)
    return (lo + hi) / 2


def analyse_bond(
    clean_price: float,
    coupon_pct: float,
    maturity: date,
    settlement: date,
    tax_pct: float,
    freq: int = 2,
    stamp_duty_pct: float = 0.0,
) -> BondResult:
    if maturity <= settlement:
        raise ValueError("Titolo già scaduto")
    if clean_price <= 0 or coupon_pct < 0:
        raise ValueError("Prezzo o cedola non validi")
    if freq not in (1, 2, 4):
        raise ValueError("Frequenza cedola: 1, 2 o 4")

    tax = tax_pct / 100
    if coupon_pct == 0:
        accrued, dates, coupon = 0.0, [maturity], 0.0
    else:
        previous, dates = _coupon_dates(settlement, maturity, freq)
        coupon = coupon_pct / freq
        accrued = coupon * (settlement - previous).days / (dates[0] - previous).days

    def flows(cpn: float, redemption: float) -> list[tuple[float, float]]:
        return [
            ((d - settlement).days / 365, cpn + (redemption if d == maturity else 0)) for d in dates
        ]

    gross = flows(coupon, 100.0)
    dirty = clean_price + accrued
    y = _solve_yield(gross, dirty)
    # Conservative: gains taxed at redemption, losses give no credit against coupons.
    redemption_net = 100.0 - tax * max(0.0, 100.0 - clean_price)
    net = flows(coupon * (1 - tax), redemption_net)
    y_net = _solve_yield(net, clean_price + accrued * (1 - tax)) - stamp_duty_pct / 100

    macaulay = sum(t * cf / (1 + y) ** t for t, cf in gross) / dirty
    return BondResult(
        accrued=accrued,
        dirty_price=dirty,
        gross_yield=y * 100,
        net_yield=y_net * 100,
        macaulay=macaulay,
        modified_duration=macaulay / (1 + y),
        price_if_rates_up_1pt=_pv(gross, y + 0.01) - accrued,
        price_if_rates_down_1pt=_pv(gross, y - 0.01) - accrued,
    )
