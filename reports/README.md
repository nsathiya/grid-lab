# Reports

- **figures/** — Matplotlib outputs (price plots, SOC/dispatch)
- **backtests/** — Backtest result parquet and run reports

Generate with:

```bash
gridlabs backtest --config configs/backtest_default.yaml
gridlabs report --run-id latest --out reports/backtests/latest
```
