# GridLabs

> **Is there measurable, regime-robust alpha in battery dispatch optimization?**

GridLabs v1 is a research-grade backtesting and optimization engine for battery assets in ERCOT.

---

## Quick start

| Step | Command |
|------|--------|
| **Install** | `pip install -e .` (use a venv; Python 3.11+ recommended) |
| **Tests** | `PYTHONPATH=src pytest tests/ -v` |
| **Ingest** | Place ERCOT LMP CSV/parquet in `data/raw/`, then run:<br>`gridlabs ingest --source ercot --start 2022-01-01 --end 2024-12-31 --nodes HB_NORTH,HB_HOUSTON` |
| **Backtest** | `gridlabs backtest --config configs/backtest_default.yaml` |
| **Report** | `gridlabs report --run-id latest --out reports/backtests/latest` |

**Config files:** `configs/battery_default.yaml`, `configs/backtest_default.yaml`, `configs/nodes.yaml`

---

## Mission

Determine whether intelligent dispatch + regime modeling can generate measurable, regime-robust alpha for battery assets in ERCOT.

---

## 1. System architecture

### Stack

- **Python** 3.11+
- **Pandas** or Polars
- **NumPy**
- **CVXPy** (for LP optimization)
- **DuckDB** (preferred) or SQLite
- **Matplotlib** (no seaborn)
- **Jupyter** (analysis only)

No frontend. No cloud infra required for v1.

---

## 2. Data layer

### 2.1 Required inputs

**ERCOT Real-Time LMP**

- 15-minute resolution
- Minimum 2 years (target 3+)
- At least:
  - 1 Hub (e.g., HB_NORTH)
  - 1 volatile / congested node

**Optional (Phase 2):** Day-Ahead prices, ancillary prices

### 2.2 Data schema

**Table: `prices`**

| Column    | Type     |
|-----------|----------|
| timestamp | datetime |
| node      | string   |
| lmp       | float    |

**Requirements:**

- Uniform 15-min intervals
- Timezone normalized
- No missing intervals (must fill or flag)
- Strict chronological order

If timestamps are wrong, everything downstream is invalid.

---

## 3. Battery model

### 3.1 Static parameters

```
power_mw = 100
energy_mwh = 200
round_trip_eff = 0.90
eta_c = eta_d = sqrt(round_trip_eff)
soc_min = 0
soc_max = 200
timestep_hours = 0.25
cycle_cost_per_mwh = 0.0   # optional
```

### 3.2 State variables

- SOC_t
- charge_mw_t
- discharge_mw_t
- revenue_t

### 3.3 SOC update equation

**Charging:**

```
soc_{t+1} = soc_t + eta_c * charge_mw * timestep_hours
```

**Discharging:**

```
soc_{t+1} = soc_t - (discharge_mw * timestep_hours / eta_d)
```

SOC must remain within bounds.

---

## 4. Strategy layer (core of v1)

Implement three strategies.

### Strategy 1 — Naive threshold arbitrage

- If **price < X** → charge at max power
- If **price > Y** → discharge at max power
- Else → idle

Test multiple threshold pairs. **Purpose:** sanity-check baseline.

### Strategy 2 — Rolling lookahead (heuristic)

At each timestep:

- Look ahead N hours (12–24)
- Use simple forecast proxy (rolling mean or lag-based)
- Allocate SOC accordingly

Not perfect foresight; simulates realistic limited signal.

### Strategy 3 — Perfect foresight upper bound (LP)

Theoretical maximum revenue under physical constraints. **Used as:** ceiling benchmark.

---

## 5. Perfect foresight optimization (LP formulation)

### 5.1 Notation

- Time intervals: *t* = 1..*T*
- **Given:** *p_t* (price), Δ (timestep 0.25 h), *P* (max power MW), *E* (energy MWh), *η_c*, *η_d*, *s_0* (initial SOC)
- **Decision variables:** *x_t* ≥ 0 (charge power), *y_t* ≥ 0 (discharge power), *s_t* (SOC)

### 5.2 Objective

Maximize:

- **Arbitrage:** Σ_t ( *p_t* · *y_t* · Δ − *p_t* · *x_t* · Δ )
- **Minus degradation proxy:** *c_deg* · Σ_t ( *x_t* + *y_t* ) · Δ

### 5.3 SOC dynamics

*s_t* = *s_{t−1}* + *η_c* · *x_t* · Δ − (1 / *η_d*) · *y_t* · Δ

### 5.4 Constraints

- 0 ≤ *x_t* ≤ *P*
- 0 ≤ *y_t* ≤ *P*
- 0 ≤ *s_t* ≤ *E*

### 5.5 Optional: prevent simultaneous charge & discharge (MILP)

Introduce binary *z_t*:

- *x_t* ≤ *P* · *z_t*
- *y_t* ≤ *P* · (1 − *z_t*)

Start with LP; add MILP only if necessary.

---

## 6. Regime tagging module

For each day compute:

- Max price
- Mean price
- Std deviation
- % negative intervals
- % intervals > $300

**Example rules:**

```python
if max_price > 1000:
    regime = "scarcity"
elif negative_pct > 0.15:
    regime = "high_wind"
elif std_dev > threshold:
    regime = "volatile"
else:
    regime = "normal"
```

Manual inspection required initially.

---

## 7. Risk & performance metrics

For each strategy compute:

- Total revenue
- Revenue per MW
- Mean daily revenue
- Std dev daily revenue
- Max drawdown
- CVaR (95%)
- Spike capture rate
- Negative price capture rate
- Revenue concentration (% from top 5 days)

No serious trading system ignores downside.

---

## 8. Analysis layer

Must answer:

- Which strategy wins by regime?
- Is uplift stable across years?
- Is performance spike-dependent?
- What if spike frequency drops 20%?
- What if battery capacity halves?

Sensitivity analysis required.

---

## 9. Folder structure

```
gridlabs/
  configs/
  data/
    raw/
    processed/
    duckdb/
  notebooks/
  reports/
  src/
    gridlabs/
      cli/
      core/
      data/
      models/
      strategies/
      sim/
      regimes/
      metrics/
      analysis/
      viz/
  tests/
  scripts/
```

**Core modules:**

- `models/battery.py` — Battery physics + SOC constraints
- `sim/engine.py` — Main simulation loop
- `strategies/` — `threshold.py`, `lookahead.py`, `foresight_lp.py`
- `metrics/` — Performance + risk calculations
- `regimes/` — Feature extraction + labeling

---

## 10. CLI commands

```bash
gridlabs ingest
gridlabs backtest
gridlabs report
```

CLI can be a thin wrapper around Python modules.

---

## 11. Success criteria (brutally honest)

**v1 is successful if:**

- Uplift exists across multiple regimes
- Performance survives year-over-year
- Risk-adjusted returns improve meaningfully
- Revenue is not purely spike-dependent

**v1 fails if:**

- Strategies collapse under regime shifts
- Perfect foresight barely beats naive
- Alpha is entirely tail-driven

*Failure = signal.*

---

## 12. Timeline (full-time friendly)

| Month | Focus |
|-------|--------|
| **1** | Data ingestion, battery model |
| **2** | Strategies implemented, LP optimizer working |
| **3** | Risk metrics, regime tagging, comparative reports |

---

## Goals for v1

- Replay 3 years of ERCOT prices
- Compare 3 strategies
- Quantify uplift
- Quantify downside risk
- Explain regime behavior clearly

These will be helpful for operator conversations
