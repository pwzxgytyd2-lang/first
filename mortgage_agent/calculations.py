"""Financial helpers for estimating client savings."""
from __future__ import annotations

from dataclasses import dataclass
from math import isclose
from typing import Optional

from .config import ClientConfig


@dataclass(frozen=True)
class PaymentImpact:
    """Represents the change in a client's monthly payment."""

    new_payment: float
    monthly_savings: float


def _monthly_payment(principal: float, annual_rate_percent: float, term_months: int) -> float:
    """Calculate the monthly payment for a loan."""

    if term_months <= 0:
        raise ValueError("term_months must be positive")

    monthly_rate = annual_rate_percent / 100.0 / 12.0
    if isclose(monthly_rate, 0.0, abs_tol=1e-9):
        return principal / term_months

    factor = (1 + monthly_rate) ** term_months
    return principal * monthly_rate * factor / (factor - 1)


def _infer_principal_from_payment(
    payment: float, annual_rate_percent: float, term_months: int
) -> Optional[float]:
    """Infer the remaining principal for a loan from payment info."""

    monthly_rate = annual_rate_percent / 100.0 / 12.0
    if term_months <= 0:
        return None

    if isclose(monthly_rate, 0.0, abs_tol=1e-9):
        return payment * term_months

    factor = (1 + monthly_rate) ** term_months
    return payment * (factor - 1) / (monthly_rate * factor)


def estimate_payment_impact(client: ClientConfig, new_rate: float) -> Optional[PaymentImpact]:
    """Estimate how a new rate would affect the client's payment.

    Returns ``None`` if not enough data is available on the client record.
    """

    term = client.remaining_term_months
    if not term:
        return None

    principal = client.loan_amount
    if principal is None and client.monthly_payment is not None:
        principal = _infer_principal_from_payment(client.monthly_payment, client.current_rate, term)

    if principal is None:
        return None

    new_payment = _monthly_payment(principal, new_rate, term)

    if client.monthly_payment is not None:
        current_payment = client.monthly_payment
    else:
        current_payment = _monthly_payment(principal, client.current_rate, term)

    monthly_savings = current_payment - new_payment
    return PaymentImpact(new_payment=new_payment, monthly_savings=monthly_savings)


__all__ = ["PaymentImpact", "estimate_payment_impact"]
