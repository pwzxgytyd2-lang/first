"""Core logic for monitoring mortgage rates and notifying clients."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from threading import Event
from typing import Dict, Iterable, List

from .config import AgentConfig, ClientConfig
from .notifiers import Notifier
from .rate_providers import RateProvider, RateQuote

LOGGER = logging.getLogger(__name__)


@dataclass
class ClientNotificationState:
    """Tracks notification history for a client."""

    last_notified_rate: float | None = None

    def should_notify(self, current_rate: float) -> bool:
        """Return ``True`` if the client should be notified."""

        if self.last_notified_rate is None:
            return True
        # Notify again if the rate dropped by at least 0.05% since last alert.
        return current_rate < self.last_notified_rate - 0.05


@dataclass
class RunResult:
    """Outcome of a single agent run."""

    quote: RateQuote | None
    notified_clients: List[ClientConfig] = field(default_factory=list)


@dataclass
class MortgageRateAgent:
    """Agent that monitors mortgage rates and dispatches notifications."""

    provider: RateProvider
    clients: List[ClientConfig]
    notifiers: Iterable[Notifier]
    client_state: Dict[str, ClientNotificationState] = field(default_factory=dict)

    def evaluate_clients(self, quote: RateQuote) -> List[ClientConfig]:
        """Return the list of clients that should be notified for the quote."""

        notify_clients: List[ClientConfig] = []
        for client in self.clients:
            if quote.rate >= client.current_rate:
                continue
            state = self.client_state.setdefault(client.identifier(), ClientNotificationState())
            if state.should_notify(quote.rate):
                notify_clients.append(client)
                state.last_notified_rate = quote.rate
        return notify_clients

    def dispatch_notifications(self, clients: Iterable[ClientConfig], quote: RateQuote) -> None:
        """Send notifications to the given clients."""

        for client in clients:
            for notifier in self.notifiers:
                try:
                    notifier.notify(client, quote)
                except Exception as exc:  # pragma: no cover - defensive programming
                    LOGGER.exception("Notifier %s failed for client %s: %s", notifier, client.name, exc)

    def run_once(self) -> RunResult:
        """Fetch the current rate and notify clients if necessary."""

        try:
            quote = self.provider.get_current_rate()
        except Exception as exc:  # pragma: no cover - depends on provider
            LOGGER.exception("Failed to retrieve mortgage rate: %s", exc)
            return RunResult(quote=None, notified_clients=[])

        LOGGER.debug(
            "Fetched mortgage rate %.3f%% (source: %s at %s)",
            quote.rate,
            quote.source,
            quote.timestamp.isoformat(),
        )

        clients_to_notify = self.evaluate_clients(quote)
        if not clients_to_notify:
            LOGGER.info("No clients to notify for rate %.3f%%", quote.rate)
            return RunResult(quote=quote, notified_clients=[])

        LOGGER.info("Dispatching notifications to %d client(s) for rate %.3f%%", len(clients_to_notify), quote.rate)
        self.dispatch_notifications(clients_to_notify, quote)
        return RunResult(quote=quote, notified_clients=clients_to_notify)

    def start(self, poll_interval_minutes: int, stop_event: Event | None = None) -> None:
        """Continuously poll for rates and notify clients."""

        interval_seconds = poll_interval_minutes * 60
        LOGGER.info("Starting mortgage rate agent with poll interval %d minutes", poll_interval_minutes)
        stop_event = stop_event or Event()
        while not stop_event.is_set():
            self.run_once()
            stop_event.wait(interval_seconds)


def build_agent(config: AgentConfig, provider: RateProvider, notifiers: Iterable[Notifier]) -> MortgageRateAgent:
    """Helper to construct the agent from configuration."""

    return MortgageRateAgent(provider=provider, clients=config.clients, notifiers=notifiers)


__all__ = ["MortgageRateAgent", "ClientNotificationState", "RunResult", "build_agent"]
