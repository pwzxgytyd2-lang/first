"""Mortgage rate providers."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import requests


@dataclass(frozen=True)
class RateQuote:
    """Represents a single mortgage rate quote."""

    rate: float
    timestamp: datetime
    source: str


class RateProvider:
    """Protocol describing objects that can provide mortgage rates."""

    def get_current_rate(self) -> RateQuote:  # pragma: no cover - interface definition
        raise NotImplementedError


class FREDMortgageRateProvider(RateProvider):
    """Fetch mortgage rates from the St. Louis FRED API."""

    API_URL = "https://api.stlouisfed.org/fred/series/observations"

    def __init__(
        self,
        api_key: str,
        series_id: str = "MORTGAGE30US",
        session: Optional[requests.Session] = None,
    ) -> None:
        if not api_key:
            raise ValueError("A FRED API key is required")
        self.api_key = api_key
        self.series_id = series_id
        self._session = session or requests.Session()

    def get_current_rate(self) -> RateQuote:
        params = {
            "api_key": self.api_key,
            "series_id": self.series_id,
            "file_type": "json",
            "sort_order": "desc",
            "limit": 1,
        }
        response = self._session.get(self.API_URL, params=params, timeout=10)
        response.raise_for_status()
        payload = response.json()
        observations = payload.get("observations", [])
        if not observations:
            raise RuntimeError("FRED API returned no observations")

        latest = observations[0]
        raw_rate = latest.get("value")
        if raw_rate in {None, "."}:
            raise RuntimeError("FRED API returned an invalid rate value")
        rate = float(raw_rate)

        raw_date = latest.get("date")
        timestamp = datetime.strptime(raw_date, "%Y-%m-%d")

        return RateQuote(rate=rate, timestamp=timestamp, source="FRED")


class StaticRateProvider(RateProvider):
    """A provider that always returns the same rate. Useful for tests."""

    def __init__(self, rate: float, timestamp: Optional[datetime] = None) -> None:
        self.rate = rate
        self.timestamp = timestamp or datetime.utcnow()

    def get_current_rate(self) -> RateQuote:
        return RateQuote(rate=self.rate, timestamp=self.timestamp, source="static")


class ManualRateProvider(RateProvider):
    """A provider that returns a manually supplied rate."""

    def __init__(self, rate: float, source: str = "manual input") -> None:
        if rate <= 0:
            raise ValueError("Manual rate must be greater than 0")
        self.rate = rate
        self.source = source

    def get_current_rate(self) -> RateQuote:
        return RateQuote(rate=self.rate, timestamp=datetime.utcnow(), source=self.source)


__all__ = [
    "FREDMortgageRateProvider",
    "ManualRateProvider",
    "RateProvider",
    "RateQuote",
    "StaticRateProvider",
]
