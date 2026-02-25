"""CLI: gridlabs ingest | backtest | report."""

import argparse
from pathlib import Path
from typing import Optional

import yaml


def _load_yaml(path: str | Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def _battery_config_from_yaml(path: str | Path) -> "BatteryConfig":
    from gridlabs.core.types import BatteryConfig
    d = _load_yaml(path)
    return BatteryConfig(
        power_mw=float(d["power_mw"]),
        energy_mwh=float(d["energy_mwh"]),
        round_trip_eff=float(d["round_trip_eff"]),
        soc_min_mwh=float(d["soc_min_mwh"]),
        soc_max_mwh=float(d["soc_max_mwh"]),
        timestep_minutes=int(d["timestep_minutes"]),
        cycle_cost_per_mwh=float(d.get("cycle_cost_per_mwh", 0.0)),
    )


def _backtest_config_from_yaml(path: str | Path) -> "BacktestConfig":
    from gridlabs.core.types import BacktestConfig
    d = _load_yaml(path)
    return BacktestConfig(
        start=d["start"],
        end=d["end"],
        node=d["node"],
        strategy=d["strategy"],
        timezone=d.get("timezone", "America/Chicago"),
    )


def cmd_ingest(
    source: str,
    start: Optional[str],
    end: Optional[str],
    nodes: Optional[list[str]],
) -> None:
    from gridlabs.data.ingest_ercot import ingest_ercot
    ingest_ercot(source=source, start=start, end=end, nodes=nodes)


def cmd_backtest(config_path: str | Path) -> None:
    from gridlabs.data.store import read_parquet
    from gridlabs.sim.engine import run_backtest
    from gridlabs.strategies.threshold import ThresholdArbitrage
    from gridlabs.strategies.lookahead import LookaheadStrategy
    from gridlabs.strategies.foresight_lp import ForesightLPStrategy, solve_foresight_lp

    config_path = Path(config_path)
    backtest_cfg = _backtest_config_from_yaml(config_path)
    battery_cfg = _battery_config_from_yaml(config_path.parent / "battery_default.yaml")
    processed = config_path.parent.parent / "data" / "processed" / "prices.parquet"
    if not processed.exists():
        print("No data/processed/prices.parquet; run 'gridlabs ingest' first.")
        return
    prices = read_parquet(processed)
    node = backtest_cfg.node
    start = str(backtest_cfg.start)
    end = str(backtest_cfg.end)
    df = prices.loc[(prices["node"] == node) & (prices["timestamp"].astype(str) >= start) & (prices["timestamp"].astype(str) <= end)]
    if df.empty:
        print(f"No prices for node={node} in [{start}, {end}].")
        return

    strategy_name = backtest_cfg.strategy
    if strategy_name == "threshold":
        strategy = ThresholdArbitrage(
            power_mw=battery_cfg.power_mw,
            charge_threshold=-10.0,
            discharge_threshold=50.0,
        )
    elif strategy_name == "lookahead":
        strategy = LookaheadStrategy(power_mw=battery_cfg.power_mw, lookahead_intervals=48)
    elif strategy_name == "foresight_lp":
        # Daily perfect foresight: solve LP per day, then replay
        strategy = ForesightLPStrategy(
            power_mw=battery_cfg.power_mw,
            energy_mwh=battery_cfg.energy_mwh,
            eta_c=battery_cfg.eta_c,
            eta_d=battery_cfg.eta_d,
            timestep_hours=battery_cfg.timestep_hours,
            cycle_cost_per_mwh=battery_cfg.cycle_cost_per_mwh,
        )
        # For simplicity: one LP over full horizon (can switch to daily later)
        import numpy as np
        p = df["lmp"].values
        dt = battery_cfg.timestep_hours
        x, y, s, _ = solve_foresight_lp(
            p, dt, battery_cfg.power_mw, battery_cfg.energy_mwh,
            battery_cfg.eta_c, battery_cfg.eta_d, battery_cfg.soc_min_mwh,
            battery_cfg.cycle_cost_per_mwh,
        )
        strategy.set_schedule(x, y)
    else:
        print(f"Unknown strategy: {strategy_name}")
        return

    result = run_backtest(df, strategy, battery_cfg, node)
    out_dir = Path("reports/backtests")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "latest_backtest.parquet"
    result.to_parquet(out_path, index=False)
    print(f"Backtest done. Results: {len(result)} rows -> {out_path}")
    print(f"Total PnL: {result['pnl'].sum():.2f}")


def cmd_report(run_id: str, out: Optional[str]) -> None:
    from gridlabs.data.store import read_parquet
    out_path = Path(out or f"reports/backtests/{run_id}")
    out_path.mkdir(parents=True, exist_ok=True)
    parquet_path = Path("reports/backtests") / f"{run_id}.parquet"
    if not parquet_path.exists():
        parquet_path = Path("reports/backtests/latest_backtest.parquet")
    if not parquet_path.exists():
        print("No backtest result found. Run 'gridlabs backtest' first.")
        return
    df = read_parquet(parquet_path)
    from gridlabs.viz.plots import plot_soc_and_dispatch
    plot_soc_and_dispatch(df, title=f"Backtest {run_id}", path=out_path / "soc_dispatch.png")
    print(f"Report written to {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="gridlabs", description="GridLabs v1 backtesting and optimization")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest_p = sub.add_parser("ingest", help="Ingest ERCOT price data")
    ingest_p.add_argument("--source", default="ercot")
    ingest_p.add_argument("--start", default=None)
    ingest_p.add_argument("--end", default=None)
    ingest_p.add_argument("--nodes", default=None, help="Comma-separated node list, e.g. HB_NORTH,HB_HOUSTON")

    backtest_p = sub.add_parser("backtest", help="Run backtest from config")
    backtest_p.add_argument("--config", default="configs/backtest_default.yaml")

    report_p = sub.add_parser("report", help="Generate report for a run")
    report_p.add_argument("--run-id", default="latest")
    report_p.add_argument("--out", default=None)

    args = parser.parse_args()
    if args.command == "ingest":
        nodes = [n.strip() for n in args.nodes.split(",")] if args.nodes else None
        cmd_ingest(args.source, args.start, args.end, nodes)
    elif args.command == "backtest":
        cmd_backtest(args.config)
    elif args.command == "report":
        cmd_report(args.run_id, args.out)


if __name__ == "__main__":
    main()
