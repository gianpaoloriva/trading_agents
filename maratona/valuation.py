"""Intrinsic value: ten years of earnings versus a ten-year government bond (CICC, ch. XXIV)."""

from __future__ import annotations


def intrinsic_value(
    earnings_per_share: float, growth_pct: float, discount_pct: float, terminal_pct: float
) -> float:
    if earnings_per_share <= 0:
        raise ValueError("Utile per azione non positivo: valore intrinseco non calcolabile")
    if discount_pct - terminal_pct < 1:
        raise ValueError("Tasso di sconto troppo vicino alla crescita terminale")
    g, r, gt = growth_pct / 100, discount_pct / 100, terminal_pct / 100
    value = sum(earnings_per_share * (1 + g) ** t / (1 + r) ** t for t in range(1, 11))
    last = earnings_per_share * (1 + g) ** 10
    return value + last * (1 + gt) / (r - gt) / (1 + r) ** 10


def scenarios(eps: float, growth_pct: float, risk_free_pct: float, cfg: dict) -> dict[str, float]:
    """Prudent halves the expected growth; pessimistic assumes no growth at all."""
    growth = min(growth_pct, cfg["crescita_max"])
    discount = risk_free_pct + cfg["premio_rischio"]
    terminal = cfg["crescita_terminale"]
    cases = {
        "pessimista": min(growth, 0.0),
        "prudente": growth / 2 if growth > 0 else growth,
        "base": growth,
    }
    return {k: intrinsic_value(eps, g, discount, terminal) for k, g in cases.items()}
