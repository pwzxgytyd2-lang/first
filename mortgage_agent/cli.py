"""Command line interface for the mortgage rate agent."""
from __future__ import annotations

import argparse
import logging
import os
from typing import Iterable

from .agent import build_agent
from .config import AgentConfig, load_config
from .notifiers import Notifier, build_notifiers
from .rate_providers import FREDMortgageRateProvider, RateProvider

LOGGER = logging.getLogger(__name__)


def configure_logging(verbosity: int) -> None:
    """Configure application logging."""

    level = logging.WARNING
    if verbosity == 1:
        level = logging.INFO
    elif verbosity >= 2:
        level = logging.DEBUG

    logging.basicConfig(level=level, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


def _build_provider(config: AgentConfig) -> RateProvider:
    provider_type = config.provider.type.lower()
    options = config.provider.options
    if provider_type == "fred":
        api_key = options.get("api_key") or os.environ.get("FRED_API_KEY")
        series_id = options.get("series_id", "MORTGAGE30US")
        return FREDMortgageRateProvider(api_key=api_key, series_id=series_id)
    raise ValueError(f"Unsupported provider type: {config.provider.type}")


def _build_notifiers(config: AgentConfig) -> Iterable[Notifier]:
    return build_notifiers(config.notifications.email, config.notifications.console)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Mortgage rate alert agent")
    parser.add_argument("--config", required=True, help="Path to configuration YAML file")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run the agent a single time and exit instead of watching continuously",
    )
    parser.add_argument("-v", "--verbose", action="count", default=0, help="Increase verbosity")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    configure_logging(args.verbose)

    config = load_config(args.config)
    provider = _build_provider(config)
    notifiers = _build_notifiers(config)
    agent = build_agent(config, provider, notifiers)

    if args.once:
        agent.run_once()
    else:
        agent.start(config.poll_interval_minutes)

    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
