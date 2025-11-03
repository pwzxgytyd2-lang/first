"""Notification backends for the mortgage rate agent."""
from __future__ import annotations

import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Iterable

from .calculations import estimate_payment_impact
from .config import ClientConfig, EmailNotificationConfig
from .rate_providers import RateQuote

LOGGER = logging.getLogger(__name__)


class Notifier:
    """Base notifier class."""

    def notify(self, client: ClientConfig, quote: RateQuote) -> None:  # pragma: no cover - interface definition
        raise NotImplementedError


class ConsoleNotifier(Notifier):
    """A notifier that prints notifications to stdout."""

    def notify(self, client: ClientConfig, quote: RateQuote) -> None:
        impact = estimate_payment_impact(client, quote.rate)
        if impact:
            LOGGER.info(
                (
                    "Mortgage rate alert for %s: %.3f%% (source: %s, timestamp: %s; client rate: %.3f%%). "
                    "Est. new payment: $%s (monthly savings: $%s)."
                ),
                client.name,
                quote.rate,
                quote.source,
                quote.timestamp.isoformat(),
                client.current_rate,
                f"{impact.new_payment:,.2f}",
                f"{impact.monthly_savings:,.2f}",
            )
        else:
            LOGGER.info(
                "Mortgage rate alert for %s: %.3f%% (source: %s, timestamp: %s; client rate: %.3f%%)",
                client.name,
                quote.rate,
                quote.source,
                quote.timestamp.isoformat(),
                client.current_rate,
            )


@dataclass
class EmailNotifier(Notifier):
    """Send mortgage rate alerts over SMTP."""

    config: EmailNotificationConfig

    def notify(self, client: ClientConfig, quote: RateQuote) -> None:
        if not client.email:
            LOGGER.warning("Skipping e-mail notification for %s: no address provided", client.name)
            return

        msg = EmailMessage()
        sender = self.config.sender or self.config.username
        msg["From"] = sender
        msg["To"] = client.email
        msg["Subject"] = f"Mortgage rate alert: {quote.rate:.3f}%"
        impact = estimate_payment_impact(client, quote.rate)
        if impact:
            savings_line = (
                "With this rate you could pay approximately ${new_payment:,.2f} per month, "
                "saving about ${savings:,.2f} monthly.\n"
            ).format(new_payment=impact.new_payment, savings=impact.monthly_savings)
        else:
            savings_line = ""

        msg.set_content(
            (
                "Hello {name},\n\n"
                "Mortgage rates have fallen to {rate:.3f}% as of {timestamp} (source: {source}).\n"
                "Your current mortgage rate on file is {current_rate:.3f}%.\n"
                "{savings_line}"
                "\nThis is an automated notification."
            ).format(
                name=client.name,
                rate=quote.rate,
                timestamp=quote.timestamp.strftime("%Y-%m-%d %H:%M UTC"),
                source=quote.source,
                current_rate=client.current_rate,
                savings_line=savings_line,
            )
        )

        try:
            with smtplib.SMTP(self.config.host, self.config.port, timeout=10) as smtp:
                if self.config.use_tls:
                    smtp.starttls()
                smtp.login(self.config.username, self.config.password)
                smtp.send_message(msg)
        except Exception as exc:  # pragma: no cover - depends on external infra
            LOGGER.exception("Failed to send e-mail notification: %s", exc)


def build_notifiers(config: EmailNotificationConfig | None, enable_console: bool) -> Iterable[Notifier]:
    """Create notifier instances from configuration."""

    notifiers: list[Notifier] = []
    if enable_console:
        notifiers.append(ConsoleNotifier())
    if config:
        notifiers.append(EmailNotifier(config=config))
    return notifiers


__all__ = ["ConsoleNotifier", "EmailNotifier", "Notifier", "build_notifiers"]
