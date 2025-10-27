# Mortgage Rate Alert Agent

This repository contains a small Python agent that monitors mortgage rates and notifies
clients when the rate falls below their personal threshold.

## Features

- Fetches U.S. 30-year fixed mortgage rates from the [FRED API](https://fred.stlouisfed.org/).
- Allows multiple clients with individual alert thresholds.
- Sends notifications via the console and/or SMTP e-mail.
- Can run once (e.g., from a cron job) or continuously poll on an interval.

## Getting Started

1. **Install dependencies**

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Create a configuration file**

   Copy the example file and adjust values for your environment.

   ```bash
   cp config.example.yaml config.yaml
   ```

   Update the copy with your [FRED API key](https://fred.stlouisfed.org/docs/api/api_key.html),
   client thresholds, and SMTP credentials.

3. **Run the agent**

   Run once:

   ```bash
   python -m mortgage_agent.cli --config config.yaml --once -v
   ```

   Run continuously (polling every `poll_interval_minutes`):

   ```bash
   python -m mortgage_agent.cli --config config.yaml -v
   ```

## Configuration Reference

See `config.example.yaml` for a complete example. Key fields include:

- `provider.type`: currently only `fred` is supported.
- `provider.api_key`: FRED API key (or set `FRED_API_KEY` environment variable).
- `clients`: list of clients with `name`, `threshold`, and contact information.
- `notifications.console`: enable console logging notifications.
- `notifications.email`: SMTP configuration for e-mail alerts.
- `poll_interval_minutes`: minutes between checks when running continuously.

## Development

Run a quick static check to ensure the project has no syntax errors:

```bash
python -m compileall mortgage_agent
```

Contributions and improvements are welcome!
