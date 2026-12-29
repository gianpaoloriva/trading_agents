"""Market data: Yahoo Finance for quotes and fundamentals, ECB for euro rates."""

from __future__ import annotations

import csv
import io
import math
import ssl
import urllib.request
from datetime import date

import certifi
import yfinance as yf

ECB = "https://data-api.ecb.europa.eu/service/data/{}?lastNObservations=1&format=csvdata"
CURVE = "YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_{}"
RATES = {
    "BCE, tasso sui depositi": "FM/D.U2.EUR.4F.KR.DFR.LEV",
    "Curva AAA area euro 3 mesi": CURVE.format("3M"),
    "Curva AAA area euro 1 anno": CURVE.format("1Y"),
    "Curva AAA area euro 2 anni": CURVE.format("2Y"),
    "Curva AAA area euro 5 anni": CURVE.format("5Y"),
    "Curva AAA area euro 10 anni": CURVE.format("10Y"),
    "Curva AAA area euro 30 anni": CURVE.format("30Y"),
    "Italia, titoli di Stato 10 anni (media mensile)": "IRS/M.IT.L.L40.CI.0000.EUR.N.Z",
    "Inflazione area euro (annua)": "HICP/M.U2.N.000000.4D0.ANR",
}


class MarketDataError(RuntimeError):
    pass


def ecb_latest(series: str) -> tuple[float, str]:
    """Latest observation and its period. Curve points are converted to annual compounding."""
    context = ssl.create_default_context(cafile=certifi.where())
    try:
        with urllib.request.urlopen(ECB.format(series), timeout=20, context=context) as response:
            row = next(csv.DictReader(io.StringIO(response.read().decode("utf-8"))))
        value = float(row["OBS_VALUE"])
    except (OSError, StopIteration, KeyError, ValueError) as exc:
        raise MarketDataError(f"BCE {series}: {exc}") from exc
    if series.startswith("YC/"):
        value = (math.exp(value / 100) - 1) * 100
    return value, row["TIME_PERIOD"]


def quote(ticker: str) -> tuple[float, str]:
    try:
        info = yf.Ticker(ticker).info
        price, currency = float(info["regularMarketPrice"]), str(info["currency"])
    except Exception as exc:  # yfinance raises many unrelated types
        raise MarketDataError(f"Yahoo {ticker}: {exc!r}") from exc
    if not math.isfinite(price) or price <= 0:
        raise MarketDataError(f"Yahoo {ticker}: prezzo non valido")
    return price, currency


def peak_close(ticker: str, since: date) -> float | None:
    try:
        closes = yf.Ticker(ticker).history(start=since.isoformat(), auto_adjust=False)["Close"]
    except Exception as exc:
        raise MarketDataError(f"Yahoo {ticker}, storico: {exc!r}") from exc
    closes = closes.dropna()
    return float(closes.max()) if len(closes) else None


def eur_per_unit(currency: str) -> float:
    """EUR value of one unit. London quotes in pence come back as GBp."""
    if currency == "EUR":
        return 1.0
    if currency in ("GBp", "GBX"):
        return eur_per_unit("GBP") / 100
    return 1 / quote(f"EUR{currency}=X")[0]


def fundamentals(ticker: str) -> tuple[dict, dict]:
    """Yahoo `info` plus the annual statement lines the Blender needs, newest year first."""
    try:
        t = yf.Ticker(ticker)
        info = t.info
        frames = [t.income_stmt, t.balance_sheet, t.cashflow]
        dividends = t.dividends
    except Exception as exc:
        raise MarketDataError(f"Yahoo {ticker}: {exc!r}") from exc
    if not info.get("marketCap"):
        raise MarketDataError(f"Yahoo {ticker}: fondamentali assenti (ticker errato o ETF?)")
    lines: dict = {}
    for frame in frames:
        for name in frame.index:
            row = frame.loc[name]
            lines[name] = {c.year: float(v) for c, v in row.items() if v == v}
    years: dict[int, float] = {}
    for stamp, amount in dividends.items():
        years[stamp.year] = years.get(stamp.year, 0.0) + float(amount)
    lines["_dividends"] = years
    return info, lines
