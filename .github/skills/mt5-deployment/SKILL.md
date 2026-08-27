---
name: mt5-deployment
description: "Use when deploying, operating, or troubleshooting the MT5 AI Trader, including model training, backtesting, demo validation, Windows services, Linux systemd, Docker, health checks, backups, monitoring, and live-trading safety gates."
argument-hint: Describe the target platform, deployment stage, and current symptom or goal.
---

# MT5 AI Trader Deployment

Operate this repository as a staged trading-system deployment. Preserve the distinction between the web dashboard and the MetaTrader worker, and never treat a successful process start as proof that trading is safe.

## 1. Establish context

1. Identify the requested stage: setup, train, backtest, demo, production, monitoring, incident response, or rollback.
2. Identify the target platform: Windows service, Linux/systemd, or Docker.
3. Read the relevant repository documentation before changing commands or configuration:
   - `DEPLOYMENT.md` for the complete deployment contract.
   - `QUICK_START.md` for platform commands and operator checks.
   - `.env.example` and `.env.prod` handling for configuration.
   - `docker-compose.yml` when using containers.
4. Inspect the actual scripts before relying on documentation: `deploy/start_bot.py`, `deploy/health_check.py`, `deploy/backup_models.py`, and `deploy/install_service.bat`.
5. Check the current git status and preserve unrelated user changes.

If the request is ambiguous, ask for the platform and stage before issuing destructive or live-trading commands.

## 2. Validate prerequisites

Confirm all of the following before starting the bot:

- The correct Python environment is selected and dependencies are installed from the repository requirements.
- MetaTrader 5 is installed, running, reachable, and configured for the intended account.
- `.env.prod` exists where the application expects it, contains the required MT5 credentials and server values, and is not committed or exposed in logs.
- `models/` contains the trained model required by the selected symbols.
- `logs/` and `backups/` are writable.
- The configured symbols, timeframe, lookback, account, and terminal path are correct.
- `DEMO_MODE`, `TRADING_ENABLED`, position sizing, daily-loss, and total-drawdown limits are explicitly reviewed.
- Alerting is configured when operational monitoring depends on it.

Do not print passwords, tokens, or full environment files. Redact secrets in diagnostic output.

## 3. Train and evaluate the model

Run training against the intended symbol and a meaningful history, then run the saved model through the backtest path:

```powershell
python mt5_ai_trader/main.py train --symbol EURUSD --bars 5000
python mt5_ai_trader/main.py backtest --symbol EURUSD --bars 10000 --balance 50000
```

Record the generated model, backtest log, timestamp, symbol, timeframe, and balance assumptions. Require the project’s stated thresholds unless the user explicitly approves different acceptance criteria:

- Win rate greater than 45%.
- Profit factor greater than 1.5.
- Maximum drawdown less than 20%.
- Sharpe ratio greater than 1.0.

A passing backtest is necessary but insufficient. Stop and report the failed metric or missing artifact rather than deploying.

## 4. Run staged demo validation

Before real-money trading:

1. Use a demo account with small position sizing.
2. Run live market data for at least 1-2 weeks; use the longer six-week checklist when practical.
3. Verify signals, fills, spread filtering, SL/TP calculations, trailing stops, daily loss limits, maximum drawdown handling, news blackout behavior, and restart recovery.
4. Compare logged trades and account activity. Investigate discrepancies, repeated restarts, rejected orders, missing logs, and unexpected exposure.
5. Run `python deploy/health_check.py` daily and retain the output and logs.

Do not enable live trading merely because the bot has remained online. Require evidence that risk controls behave correctly under realistic conditions.

## 5. Deploy by platform

### Windows service

Use the repository root as the working directory. Prefer the project virtual environment’s Python executable. Install the service with `deploy/install_service.bat` as Administrator, or configure NSSM/Task Scheduler with:

- Program: the selected environment’s `python.exe`.
- Arguments: `deploy/start_bot.py`.
- Start directory: the repository root.
- Separate stdout and stderr logs.
- Automatic startup only after demo acceptance.

Verify with:

```powershell
sc query MT5Trader
python deploy/health_check.py
Get-Content logs\service.log -Tail 50
Get-Content logs\bot_runner.log -Tail 50
```

### Linux/systemd

Use `deploy/setup_linux.sh` only after reviewing its paths and service definition. Configure credentials with restrictive file permissions, then start and enable the service:

```bash
sudo systemctl start mt5trader
sudo systemctl enable mt5trader
sudo systemctl status mt5trader
sudo journalctl -u mt5trader -n 50
```

Confirm that the host can actually run the MT5 terminal and worker. Do not assume a generic Linux host can support the MetaTrader dependency.

### Docker

Treat the dashboard/API and MT5 worker as separate deployment concerns. Start only the web services for a web-only deployment:

```bash
docker compose up -d api dashboard
```

Start the worker only on a compatible, configured host and only with the trader profile:

```bash
docker compose --profile trader up -d mt5_trader
```

Before exposing the dashboard, require HTTPS and network restrictions. The repository documentation states that bot control endpoints and account ownership checks are placeholders; do not expose the API publicly or store real trading passwords there until those controls are implemented.

## 6. Operate and monitor

At the beginning of each operating day:

```powershell
python deploy/health_check.py
```

Confirm status is `HEALTHY`, the expected bot process is running, recent errors are understood, disk space is sufficient, and account equity and open positions are plausible. Review `logs/app.log`, `logs/trades.csv`, and `logs/signals.csv`.

Use the platform’s service status and logs during the day. Back up models and relevant configuration with `python deploy/backup_models.py` before replacing a model or changing risk settings. Keep credentials out of backups unless encrypted and explicitly required.

## 7. Respond to incidents

When the bot is offline, repeatedly restarting, placing unexpected trades, exceeding risk limits, losing MT5 connectivity, or producing corrupt/missing logs:

1. Stop new entries and disable the service or worker.
2. Inspect account positions directly in MT5 and flatten only according to the approved incident procedure.
3. Preserve logs, health output, model metadata, and the exact configuration state.
4. Check recent application and runner errors, connectivity, disk/memory, and restart counts.
5. Do not repeatedly restart a failing process. The runner is designed to halt after five restarts in one hour; investigate the cause first.
6. Restore the last known-good model/configuration only after taking a backup of the current state.
7. Re-run the prerequisite, backtest, and demo checks before resuming any live entries.

## Completion criteria

A deployment task is complete only when:

- The requested platform is running the intended component.
- Configuration and secrets are confirmed without being exposed.
- The model artifact and backtest evidence are recorded.
- Demo and risk-control gates appropriate to the stage are satisfied.
- Health checks, logs, alerts, and backups have been verified.
- The operator receives the exact status command, log locations, rollback action, and any remaining risk or blocker.

When modifying code or deployment files, make the smallest focused change, run the narrowest relevant validation immediately, then run the applicable health or dry-run check. Never claim live readiness without explicit evidence for the account, model, risk settings, and platform.
