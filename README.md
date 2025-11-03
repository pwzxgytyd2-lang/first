# Mortgage Rate Alert Agent

This repository contains a small Python agent that monitors mortgage rates and notifies
clients when the rate falls below the mortgage rate they currently pay.

## Features

- Accepts a manual daily rate that you provide or fetches U.S. 30-year fixed mortgage
  rates from the [FRED API](https://fred.stlouisfed.org/).
- Allows multiple clients with their own current mortgage rate data.
- Sends notifications via the console and/or SMTP e-mail.
- Estimates how a lower rate would affect a client's monthly payment when sufficient
  loan information is supplied.
- Can run once (e.g., from a cron job), continuously poll, or render a real-time
  terminal dashboard.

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

   Update the copy with either your manual rate workflow or your
   [FRED API key](https://fred.stlouisfed.org/docs/api/api_key.html),
   each client's current mortgage rate, and SMTP credentials. To calculate estimated
   payment savings include each client's `remaining_term_months` and either their
   current `monthly_payment` or outstanding `loan_amount`.

3. **Run the agent**

   Provide the rate you gathered for the day and run once:

   ```bash
   python -m mortgage_agent.cli --config config.yaml --rate 5.375 --once -v
   ```

   Run continuously with manual rates (reuse the same rate until you restart with a
   new value):

   ```bash
   python -m mortgage_agent.cli --config config.yaml --rate 5.375 -v
   ```

   Watch the agent in real time with a terminal dashboard:

   ```bash
   python -m mortgage_agent.cli --config config.yaml --rate 5.375 --watch
   ```

## Configuration Reference

See `config.example.yaml` for a complete example. Key fields include:

- `provider.type`: set to `manual` to supply the rate yourself or `fred` to pull from FRED.
- `provider.api_key`: FRED API key (or set `FRED_API_KEY` environment variable) when using FRED.
- `clients`: list of clients with `name`, `current_rate`, and contact information. Add
  `remaining_term_months` plus either `monthly_payment` or `loan_amount` to estimate
  monthly savings when rates drop.
- `notifications.console`: enable console logging notifications.
- `notifications.email`: SMTP configuration for e-mail alerts.
- `poll_interval_minutes`: minutes between checks when running continuously.

## Development

Run a quick static check to ensure the project has no syntax errors:

```bash
python -m compileall mortgage_agent
```

Contributions and improvements are welcome!
