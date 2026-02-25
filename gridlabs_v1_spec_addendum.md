# GridLabs v1 — Spec Addendum (A + B)

This addendum covers:

- **A)** Recommended repo/folder structure + module layout
- **B)** Mathematical formulation for the **Perfect-Foresight Upper Bound** optimizer (LP/MILP)

This is designed for a **research-grade, CLI-first** build (no UI) that you can run locally.

---

## A) Repo + Folder Structure

### 1) Top-level layout

```
gridlabs/
  README.md
  pyproject.toml
  uv.lock / poetry.lock (optional)
  .gitignore

  configs/
    battery_default.yaml
    nodes.yaml
    backtest_default.yaml

  data/
    raw/                 # downloaded source files (immutable)
    processed/           # cleaned parquet/csv
    cache/               # derived intermediate artifacts
    duckdb/              # optional local duckdb file(s)

  notebooks/
    01_data_qc.ipynb
    02_strategy_sanity.ipynb
    03_regimes.ipynb
    04_backtest_report.ipynb

  reports/
    figures/
    backtests/
    README.md

  src/
    gridlabs/
      __init__.py

      cli/
        __init__.py
        main.py            # entrypoints: ingest, backtest, report

      core/
        __init__.py
        time.py            # time utilities, tz normalization, intervals
        types.py           # dataclasses / pydantic models
        logging.py         # structured logging helpers

      data/
        __init__.py
        ingest_ercot.py    # download/parsing adapters
        clean.py           # normalization, gap filling, validation
        store.py           # duckdb/sqlite I/O + parquet writers
        schemas.py         # table schemas + validation rules

      models/
        __init__.py
        battery.py         # battery physics/constraints, SOC update
        market.py          # price series helpers, slicing

      strategies/
        __init__.py
        base.py            # Strategy interface
        threshold.py       # Strategy 1: naive threshold arbitrage
        lookahead.py       # Strategy 2: rolling lookahead heuristic
        foresight_lp.py    # Strategy 3: perfect-foresight LP/MILP

      sim/
        __init__.py
        engine.py          # simulation loop that calls strategy.step()
        pnl.py             # PnL computation, fees, efficiency, cycle cost
        constraints.py     # common feasibility clamps/bounds

      regimes/
        __init__.py
        features.py        # daily features: max, std, neg_pct, spike_pct
        labeling.py        # rule-based labeling, optional clustering

      metrics/
        __init__.py
        performance.py     # revenue, per-MW, drawdown, spike capture
        risk.py            # CVaR, VaR, volatility metrics

      analysis/
        __init__.py
        compare.py         # strategy comparisons, regime slice comparisons
        attribution.py     # which intervals drove PnL; spike capture

      viz/
        __init__.py
        plots.py           # matplotlib plots (no seaborn)

  tests/
    test_battery.py
    test_engine.py
    test_ingest_clean.py
    test_foresight_lp.py

  scripts/
    run_ingest.sh
    run_backtests.sh
```

---

### 2) Core design contracts

#### BatteryConfig (example)

```yaml
# configs/battery_default.yaml
power_mw: 100
energy_mwh: 200
round_trip_eff: 0.90
soc_min_mwh: 0
soc_max_mwh: 200
timestep_minutes: 15
cycle_cost_per_mwh: 0.0   # optional degradation proxy
```

#### BacktestConfig (example)

```yaml
# configs/backtest_default.yaml
start: "2022-01-01T00:00:00"
end:   "2024-12-31T23:45:00"
node: "HB_NORTH"
strategy: "threshold"     # threshold | lookahead | foresight_lp
timezone: "America/Chicago"
```

---

### 3) CLI workflow (v1)

Minimal CLI commands you’ll want early:

- `gridlabs ingest --source ercot --start 2022-01-01 --end 2024-12-31 --nodes HB_NORTH,HB_HOUSTON`
- `gridlabs backtest --config configs/backtest_default.yaml`
- `gridlabs report --run-id <id> --out reports/backtests/<id>/`

**Implementation note:** you can keep CLI thin and call Python modules directly from notebooks until you’re ready.

---

### 4) Simulation interface

#### Strategy interface

Each strategy receives the current time, price, SOC, and returns an action.

```python
# src/gridlabs/strategies/base.py
from dataclasses import dataclass

@dataclass
class StepState:
    ts: object
    price: float
    soc_mwh: float

@dataclass
class StepAction:
    charge_mw: float = 0.0
    discharge_mw: float = 0.0

class Strategy:
    def reset(self): ...
    def step(self, state: StepState) -> StepAction: ...
```

The simulation engine enforces feasibility (SOC/power bounds), updates SOC, and computes PnL.

---

## B) Perfect-Foresight Upper Bound Optimizer (LP/MILP)

This is the “ceiling” benchmark that answers:

> *Given perfect knowledge of future prices for the horizon, what is the maximum achievable revenue under constraints?*

### 1) Notation

Time is discretized into intervals `t = 1..T`.

Known inputs:

- `p_t` = price at interval `t` ($/MWh)
- `Δ` = timestep hours (e.g., 0.25)
- `P` = max charge/discharge power (MW)
- `E` = energy capacity (MWh)
- `η_c` = charge efficiency (0–1)
- `η_d` = discharge efficiency (0–1)  
  - Often set `η_c = η_d = sqrt(round_trip_eff)`
- `s_0` = initial state of charge (MWh)
- Optional `c_deg` = degradation/cycle cost ($/MWh throughput)

Decision variables (continuous):

- `x_t` = charge power at time `t` (MW), `x_t ≥ 0`
- `y_t` = discharge power at time `t` (MW), `y_t ≥ 0`
- `s_t` = SOC at end of time `t` (MWh)

---

### 2) Objective (maximize profit)

Basic arbitrage profit (no fees, no degradation):

\[
\max \sum_{t=1}^{T} \left(p_t \cdot y_t \cdot \Delta \right) \;-\; \sum_{t=1}^{T} \left(p_t \cdot x_t \cdot \Delta \right)
\]

**Why subtract charge cost?** Charging means buying energy at price `p_t`.

Add optional degradation proxy cost based on throughput:

\[
\max \sum_{t=1}^{T} \left(p_t \cdot y_t \cdot \Delta - p_t \cdot x_t \cdot \Delta\right) \;-\; c_{deg} \sum_{t=1}^{T} (x_t + y_t)\Delta
\]

(You can refine degradation later; this is a simple proxy.)

---

### 3) SOC dynamics

SOC update with efficiencies:

\[
s_t = s_{t-1} + \eta_c \cdot x_t \cdot \Delta - \frac{1}{\eta_d} \cdot y_t \cdot \Delta
\]

With initial condition:

\[
s_0 \text{ given}
\]

---

### 4) Constraints

Power limits:

\[
0 \le x_t \le P
\]
\[
0 \le y_t \le P
\]

Energy limits:

\[
0 \le s_t \le E
\]

This is a **linear program** (LP): linear objective, linear constraints.

---

### 5) Prevent simultaneous charge & discharge (optional)

In many LP solutions, simultaneous charge/discharge is naturally disfavored (because it loses money via efficiencies), **but** if prices are negative or if there are other artifacts, you can see weird solutions.

To enforce “either charge or discharge or idle,” use a MILP:

Introduce binary `z_t ∈ {0,1}` meaning **charging mode** (1) vs **discharging mode** (0).

\[
x_t \le P \cdot z_t
\]
\[
y_t \le P \cdot (1 - z_t)
\]

Now it’s a **mixed-integer linear program (MILP)**.

**Recommendation for v1:** start with LP and add MILP if you see simultaneous behavior in edge cases.

---

### 6) Horizon choices

You can run perfect foresight in two ways:

- **Daily perfect foresight:** optimize each day independently (T = 96 intervals) with SOC carryover from previous day.
- **Rolling horizon:** optimize next 24–72 hours every step but only execute the first action (MPC style).

For v1 ceiling benchmark, **daily** is simplest and interpretable.

---

### 7) Implementation notes (CVXPy)

- LP: use `cvxpy` with a linear solver (ECOS, OSQP).
- MILP: use `cvxpy` with an integer-capable solver (CBC, GLPK_MI) if available.

Pseudo-steps:

1. Slice a day’s price vector `p` of length T.
2. Define variables `x, y, s`.
3. Add constraints for bounds + dynamics.
4. Maximize objective.
5. Extract dispatch schedule `x_t, y_t` and apply in simulator.

---

### 8) Outputs you should store

For each optimized window/day, store:

- `x_t, y_t, s_t`
- objective value
- key stats: cycles/throughput, #charge intervals, #discharge intervals
- sanity checks: any constraint violations (should be none)

These become your benchmark traces for attribution (“missed spikes”, “charged at negative prices”).

---

## Appendix: Recommended folder-level “Definition of Done” for v1

### Data ingestion DONE when:
- 2+ years of RT prices load reproducibly
- Missing intervals handled and reported
- Unit tests for timestamp continuity pass

### Simulator DONE when:
- SOC never violates bounds
- Revenue calculation matches manual checks on 1-day sample
- Deterministic runs with fixed seeds

### LP ceiling DONE when:
- Produces reasonable schedules (no pathological ping-pong)
- Reproduces intuition on simple toy price curves
- Backtest reports compare strategies vs ceiling

---
