"""Configuration loading for the mortgage rate agent."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


@dataclass(frozen=True)
class ClientConfig:
    """Represents a client that wants to be notified about mortgage rates."""

    name: str
    current_rate: float
    email: Optional[str] = None
    phone: Optional[str] = None
    monthly_payment: Optional[float] = None
    loan_amount: Optional[float] = None
    remaining_term_months: Optional[int] = None

    def identifier(self) -> str:
        """Return a unique identifier for this client."""

        return self.email or self.phone or self.name


@dataclass(frozen=True)
class ProviderConfig:
    """Configuration for the mortgage rate provider."""

    type: str
    options: Dict[str, Any]


@dataclass(frozen=True)
class EmailNotificationConfig:
    """Configuration describing how to send e-mail notifications."""

    host: str
    port: int
    username: str
    password: str
    use_tls: bool = True
    sender: Optional[str] = None


@dataclass(frozen=True)
class NotificationConfig:
    """Configuration describing enabled notification transports."""

    console: bool = False
    email: Optional[EmailNotificationConfig] = None


@dataclass(frozen=True)
class AgentConfig:
    """Top-level configuration for the mortgage rate agent."""

    provider: ProviderConfig
    clients: List[ClientConfig]
    notifications: NotificationConfig
    poll_interval_minutes: int = 60


def _load_email_config(raw: Dict[str, Any]) -> EmailNotificationConfig:
    required_fields = {"host", "port", "username", "password"}
    missing = required_fields - raw.keys()
    if missing:
        raise ValueError(f"Missing e-mail configuration fields: {', '.join(sorted(missing))}")

    return EmailNotificationConfig(
        host=raw["host"],
        port=int(raw["port"]),
        username=raw["username"],
        password=raw["password"],
        use_tls=bool(raw.get("use_tls", True)),
        sender=raw.get("sender"),
    )


def _load_notifications_config(raw: Dict[str, Any]) -> NotificationConfig:
    email_config = raw.get("email")
    return NotificationConfig(
        console=bool(raw.get("console", False)),
        email=_load_email_config(email_config) if email_config else None,
    )


def _load_provider_config(raw: Dict[str, Any]) -> ProviderConfig:
    provider_type = raw.get("type")
    if not provider_type:
        raise ValueError("The provider configuration must include a 'type' field")

    options = {k: v for k, v in raw.items() if k != "type"}
    return ProviderConfig(type=provider_type, options=options)


def _load_client(client: Dict[str, Any]) -> ClientConfig:
    if "current_rate" not in client:
        raise ValueError("Each client configuration must define a 'current_rate'")
    if not {"email", "phone"} & client.keys():
        raise ValueError("Each client configuration must define an 'email' or 'phone'")

    remaining_term = client.get("remaining_term_months")
    if remaining_term is not None and int(remaining_term) <= 0:
        raise ValueError("'remaining_term_months' must be greater than 0 when provided")

    if any(key in client for key in ("monthly_payment", "loan_amount")) and not remaining_term:
        raise ValueError(
            "Clients that specify 'monthly_payment' or 'loan_amount' must also set 'remaining_term_months'"
        )

    monthly_payment = client.get("monthly_payment")
    loan_amount = client.get("loan_amount")
    if monthly_payment is not None and float(monthly_payment) <= 0:
        raise ValueError("'monthly_payment' must be greater than 0 when provided")
    if loan_amount is not None and float(loan_amount) <= 0:
        raise ValueError("'loan_amount' must be greater than 0 when provided")

    return ClientConfig(
        name=client.get("name", "Unnamed client"),
        current_rate=float(client["current_rate"]),
        email=client.get("email"),
        phone=client.get("phone"),
        monthly_payment=float(monthly_payment) if monthly_payment is not None else None,
        loan_amount=float(loan_amount) if loan_amount is not None else None,
        remaining_term_months=int(remaining_term) if remaining_term is not None else None,
    )


def load_config(path: str | Path) -> AgentConfig:
    """Load an :class:`AgentConfig` from a YAML file."""

    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as handle:
        raw: Dict[str, Any] = yaml.safe_load(handle) or {}

    provider = _load_provider_config(raw.get("provider", {}))
    notifications = _load_notifications_config(raw.get("notifications", {}))
    clients_raw = raw.get("clients", [])
    if not clients_raw:
        raise ValueError("The configuration file must define at least one client")
    clients = [_load_client(entry) for entry in clients_raw]

    poll_interval = int(raw.get("poll_interval_minutes", 60))
    if poll_interval <= 0:
        raise ValueError("'poll_interval_minutes' must be greater than 0")

    return AgentConfig(
        provider=provider,
        clients=clients,
        notifications=notifications,
        poll_interval_minutes=poll_interval,
    )


__all__ = [
    "AgentConfig",
    "ClientConfig",
    "EmailNotificationConfig",
    "NotificationConfig",
    "ProviderConfig",
    "load_config",
]
