#!/usr/bin/env bash
# Run backtest with default config
set -e
cd "$(dirname "$0")/.."
gridlabs backtest --config configs/backtest_default.yaml
gridlabs report --run-id latest --out reports/backtests/latest
