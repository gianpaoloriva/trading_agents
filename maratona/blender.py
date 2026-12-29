"""Il Frullatore: FinanzaWorld's screening table. Missing data is reported, never guessed."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from statistics import mean


@dataclass(frozen=True)
class Check:
    voce: str
    valore: str
    soglia: str
    esito: str  # ok | no | n.d.


def _check(
    name: str, value: float | None, rule: Callable[[float], bool], threshold: str, unit: str = ""
) -> Check:
    if value is None:
        return Check(name, "n.d.", threshold, "n.d.")
    return Check(name, f"{value:,.2f}{unit}", threshold, "ok" if rule(value) else "no")


def _ratio(a: float | None, b: float | None, scale: float = 1.0) -> float | None:
    """None when the denominator is missing or not positive: the ratio would mislead."""
    return None if a is None or b is None or b <= 0 else a / b * scale


def _average_ratio(num: dict, den: dict) -> float | None:
    values = [abs(num[y]) / den[y] * 100 for y in num if den.get(y, 0) > 0]
    return mean(values) if values else None


def _cagr(series: dict) -> float | None:
    if len(series) < 3:
        return None
    first, last = min(series), max(series)
    if series[first] <= 0 or series[last] <= 0:
        return None
    return ((series[last] / series[first]) ** (1 / (last - first)) - 1) * 100


def dividend_streak(years: dict[int, float], today: date) -> int:
    """Consecutive calendar years with a dividend, ignoring the current unfinished one."""
    count, year = 0, today.year - 1
    while years.get(year, 0) > 0:
        count, year = count + 1, year - 1
    return count


def blend(info: dict, lines: dict, today: date) -> tuple[list[Check], list[str]]:
    get = info.get
    warnings: list[str] = []
    same_currency = get("currency") == get("financialCurrency")
    if not same_currency:
        warnings.append(
            f"Quotata in {get('currency')} ma bilancio in {get('financialCurrency')}: "
            "rapporti prezzo/cassa non calcolati"
        )
    if get("sector") == "Financial Services":
        warnings.append("Settore finanziario: debito, EV/FCF e margini non sono significativi")

    fcf = get("freeCashflow") if same_currency else None
    cap, pe = get("marketCap"), get("trailingPE")
    peg = get("trailingPegRatio") or get("pegRatio")
    insiders = get("heldPercentInsiders")
    roe, gross, net = get("returnOnEquity"), get("grossMargins"), get("profitMargins")
    cap_fcf = _ratio(cap, fcf)
    low, high = (300e6, 4e9) if get("currency") == "USD" else (200e6, 3e9)

    net_income = lines.get("Net Income", {})
    revenue = lines.get("Total Revenue") or lines.get("Operating Revenue", {})
    eps = lines.get("Diluted EPS") or lines.get("Basic EPS", {})
    capex = _average_ratio(lines.get("Capital Expenditure", {}), net_income)
    interest = _average_ratio(lines.get("Interest Expense", {}), lines.get("Operating Income", {}))
    span = f"{len(net_income)} anni" if net_income else "nessun anno"
    warnings.append(
        f"Yahoo offre {span} di bilanci; il Metodo ne chiede 5-10: "
        "la durevolezza va verificata sui bilanci ufficiali"
    )

    def pct(x: float | None) -> float | None:
        return None if x is None else x * 100

    checks = [
        _check("EV/FCF", _ratio(get("enterpriseValue"), fcf), lambda v: v < 10, "< 10"),
        _check("PEG", peg, lambda v: 0 < v < 0.9, "< 0,90"),
        _check("P/E", pe, lambda v: 0 < v <= 15, "< 13-15"),
        Check("Cap./FCF inferiore al P/E", "n.d.", "< P/E", "n.d.")
        if cap_fcf is None or pe is None
        else _check("Cap./FCF inferiore al P/E", cap_fcf, lambda v: v < pe, f"< {pe:.1f}"),
        _check(
            "Capitalizzazione (mln)",
            cap / 1e6 if cap else None,
            lambda v: low / 1e6 <= v <= high / 1e6,
            f"{low / 1e6:,.0f}-{high / 1e6:,.0f}",
        ),
        _check("Quota insider", pct(insiders), lambda v: 40 <= v <= 60, "40-60%", "%"),
        _check("Debito/patrimonio netto", get("debtToEquity"), lambda v: v < 20, "< 20%", "%"),
        _check("Crescita ricavi storica", _cagr(revenue), lambda v: v >= 10, ">= 10%/anno", "%"),
        _check("Crescita utili storica", _cagr(net_income), lambda v: v >= 10, ">= 10%/anno", "%"),
        _check(
            "Anni con EPS positivo",
            sum(v > 0 for v in eps.values()) if eps else None,
            lambda v: v == len(eps),
            f"{len(eps)} su {len(eps)}",
        ),
        _check(
            "Dividendo, anni di fila",
            dividend_streak(lines.get("_dividends", {}), today),
            lambda v: v >= 5,
            ">= 5",
        ),
        _check("ROE", pct(roe), lambda v: v >= 18, ">= 18%", "%"),
        _check("Margine lordo", pct(gross), lambda v: v >= 30, ">= 30-40%", "%"),
        _check("Margine netto", pct(net), lambda v: v >= 20, ">= 20%", "%"),
        _check("Interessi/utile operativo", interest, lambda v: v < 15, "< 13-15%", "%"),
        _check("Capex/utile netto", capex, lambda v: v < 40, "< 40% (ottimo < 20%)", "%"),
    ]
    return checks, warnings
