"""Currency helpers: shops price in their own currency (e.g. INR) while most competitors use USD.
All price comparisons are converted into the listing's own currency."""
from __future__ import annotations

import logging

from .http import HttpClient

log = logging.getLogger(__name__)

SYMBOLS = {"USD": "$", "INR": "₹", "EUR": "€", "GBP": "£", "CAD": "CA$", "AUD": "A$", "JPY": "¥",
           "NZD": "NZ$", "SGD": "S$", "HKD": "HK$", "PKR": "Rs ", "AED": "AED ", "BRL": "R$", "MXN": "MX$"}

# Approximate units per 1 USD - only used when the live rate service is unreachable.
FALLBACK_RATES = {"USD": 1.0, "INR": 85.0, "EUR": 0.92, "GBP": 0.79, "CAD": 1.38, "AUD": 1.53, "JPY": 150.0,
                  "NZD": 1.68, "SGD": 1.35, "HKD": 7.8, "PKR": 280.0, "AED": 3.67, "BRL": 5.4, "MXN": 18.5}

_rates: dict[str, float] | None = None


def rates() -> dict[str, float]:
    """Units per 1 USD. Free, keyless daily rates; cached for the whole run."""
    global _rates
    if _rates is None:
        _rates = dict(FALLBACK_RATES)
        try:
            data = HttpClient(qps=1.0, timeout=15, max_retries=1).request(
                "GET", "https://open.er-api.com/v6/latest/USD").json()
            if data.get("result") == "success" and data.get("rates"):
                _rates.update({k: float(v) for k, v in data["rates"].items()})
        except Exception as exc:  # offline / blocked: approximate rates are fine for positioning
            log.info("Live exchange rates unavailable (%s); using approximate rates", exc)
    return _rates


def set_rates(table: dict[str, float]) -> None:
    """For tests and offline demo."""
    global _rates
    _rates = dict(table)


def convert(amount: float, src: str, dst: str) -> float:
    src, dst = (src or "USD").upper(), (dst or "USD").upper()
    if src == dst or not amount:
        return float(amount or 0)
    r = rates()
    if src not in r or dst not in r:
        return float(amount)
    return float(amount) / r[src] * r[dst]


def symbol(currency: str) -> str:
    cur = (currency or "USD").upper()
    return SYMBOLS.get(cur, cur + " ")


def fmt(amount: float, currency: str) -> str:
    cur = (currency or "USD").upper()
    if cur in ("INR", "JPY", "PKR"):
        return f"{symbol(cur)}{amount:,.0f}"
    return f"{symbol(cur)}{amount:,.2f}"


def fmt_with_usd(amount: float, currency: str) -> str:
    """'₹692 (~$8.14)' for non-USD shops, '$12.00' for USD."""
    if (currency or "USD").upper() == "USD":
        return fmt(amount, "USD")
    return f"{fmt(amount, currency)} (~{fmt(convert(amount, currency, 'USD'), 'USD')})"


def usd_price(listing: dict) -> float:
    return convert(float(listing.get("price") or 0), listing.get("currency", "USD"), "USD")
