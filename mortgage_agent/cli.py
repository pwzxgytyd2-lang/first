"""Command line interface for the mortgage rate agent."""
from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from typing import Iterable, Sequence

from .agent import RunResult, build_agent
from .config import AgentConfig, ClientConfig, load_config
from .calculations import estimate_payment_impact
from .notifiers import Notifier, build_notifiers
from .rate_providers import FREDMortgageRateProvider, ManualRateProvider, RateProvider

LOGGER = logging.getLogger(__name__)


def configure_logging(verbosity: int) -> None:
    """Configure application logging."""

    level = logging.WARNING
    if verbosity == 1:
        level = logging.INFO
    elif verbosity >= 2:
        level = logging.DEBUG

    logging.basicConfig(level=level, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


def _build_provider(config: AgentConfig, manual_rate: float | None, manual_source: str | None) -> RateProvider:
    provider_type = config.provider.type.lower()
    options = config.provider.options
    if provider_type == "fred":
        api_key = options.get("api_key") or os.environ.get("FRED_API_KEY")
        series_id = options.get("series_id", "MORTGAGE30US")
        return FREDMortgageRateProvider(api_key=api_key, series_id=series_id)
    if provider_type == "manual":
        rate = manual_rate if manual_rate is not None else options.get("rate")
        if rate is None:
            raise ValueError("Manual provider requires a rate supplied via --rate or configuration")
        source = manual_source or options.get("source", "manual input")
        return ManualRateProvider(rate=float(rate), source=source)
    raise ValueError(f"Unsupported provider type: {config.provider.type}")


def _build_notifiers(config: AgentConfig) -> Iterable[Notifier]:
    return build_notifiers(config.notifications.email, config.notifications.console)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Mortgage rate alert agent")
    parser.add_argument("--config", required=True, help="Path to configuration YAML file")
    parser.add_argument(
        "--rate",
        type=float,
        help="Manual mortgage rate to evaluate (required for manual provider)",
    )
    parser.add_argument(
        "--rate-source",
        help="Optional label describing the origin of the provided rate",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--once",
        action="store_true",
        help="Run the agent a single time and exit instead of watching continuously",
    )
    mode_group.add_argument(
        "--watch",
        action="store_true",
        help="Continuously display client status in the terminal while monitoring",
    )
    parser.add_argument("-v", "--verbose", action="count", default=0, help="Increase verbosity")
    return parser.parse_args(argv)


def _render_watch(
    result: RunResult, clients: Sequence[ClientConfig], poll_interval_minutes: int
) -> None:
    """Render the current state of the agent in the terminal."""

    sys.stdout.write("\033[2J\033[H")  # Clear screen and move cursor home
    sys.stdout.write("Mortgage Rate Watch\n")
    sys.stdout.write("=" * 80 + "\n")

    if not result.quote:
        sys.stdout.write("Unable to retrieve rate. Retrying...\n")
        sys.stdout.flush()
        return

    quote = result.quote
    sys.stdout.write(
        f"Latest quote: {quote.rate:.3f}% (source: {quote.source}, at {quote.timestamp:%Y-%m-%d %H:%M UTC})\n"
    )
    sys.stdout.write(f"Polling every {poll_interval_minutes} minute(s). Press Ctrl+C to exit.\n\n")

    header = f"{'Client':<25} {'Client Rate':>12} {'Delta':>10} {'Est. Payment':>16} {'Savings':>12} {'Status':>16}"
    sys.stdout.write(header + "\n")
    sys.stdout.write("-" * len(header) + "\n")

    notified_ids = {client.identifier() for client in result.notified_clients}
    for client in clients:
        delta = quote.rate - client.current_rate
        if delta < 0:
            delta_str = f"▼ {abs(delta):.3f}%"
        elif delta > 0:
            delta_str = f"▲ {delta:.3f}%"
        else:
            delta_str = "="

        impact = estimate_payment_impact(client, quote.rate)
        if impact:
            payment_str = f"${impact.new_payment:,.2f}"
            savings_str = f"${impact.monthly_savings:,.2f}"
        else:
            payment_str = "-"
            savings_str = "-"

        status = "Alert sent" if client.identifier() in notified_ids else "Watching"
        row = (
            f"{client.name:<25} {client.current_rate:>12.3f}% {delta_str:>10} "
            f"{payment_str:>16} {savings_str:>12} {status:>16}"
        )
        sys.stdout.write(row + "\n")

    sys.stdout.flush()


def _watch(agent, poll_interval_minutes: int, clients: Sequence[ClientConfig]) -> None:
    interval_seconds = poll_interval_minutes * 60
    try:
        while True:
            result = agent.run_once()
            _render_watch(result, clients, poll_interval_minutes)
            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        sys.stdout.write("\nStopping mortgage rate watch.\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    configure_logging(args.verbose)

    config = load_config(args.config)
    provider = _build_provider(config, args.rate, args.rate_source)
    notifiers = _build_notifiers(config)
    agent = build_agent(config, provider, notifiers)

    if args.once:
        agent.run_once()
    elif args.watch:
        _watch(agent, config.poll_interval_minutes, config.clients)
    else:
        agent.start(config.poll_interval_minutes)

    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
