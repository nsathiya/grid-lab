
# GridLabs v1 — Full Specification

## Mission

> Determine whether intelligent dispatch + regime modeling can generate measurable, regime-robust alpha for battery assets in ERCOT.

GridLabs v1 is a research-grade backtesting and optimization engine.

It is not:
- A SaaS product
- A trading desk
- A production system

It is a conviction engine.

---

# 1. System Architecture

## Stack

- Python 3.11+
- Pandas or Polars
- NumPy
- CVXPy (for LP optimization)
- DuckDB (preferred) or SQLite
- Matplotlib
- Jupyter (analysis only)

No frontend required.

---

# 2. Data Layer

## Required Inputs

### ERCOT Real-Time LMP
- 15-minute resolution
- Minimum 2–3 years
- At least:
  - 1 Hub (e.g., HB_NORTH)
  - 1 volatile / congested node

---

## Data Schema

### prices table

| column     | type      |
|------------|-----------|
| timestamp  | datetime  |
| node       | string    |
| lmp        | float     |

Requirements:
- Uniform 15-min intervals
- Timezone normalized
- No missing intervals
- Strict chronological order

---

# 3. Battery Model

## Static Parameters

```
power_mw = 100
energy_mwh = 200
round_trip_eff = 0.90
eta_c = eta_d = sqrt(round_trip_eff)
soc_min = 0
soc_max = 200
timestep_hours = 0.25
cycle_cost_per_mwh = 0.0
```

## SOC Update

Charging:

```
soc_t+1 = soc_t + eta_c * charge_mw * timestep_hours
```

Discharging:

```
soc_t+1 = soc_t - (discharge_mw * timestep_hours / eta_d)
```

SOC must remain within bounds.

---

# 4. Strategy Layer

## Strategy 1 — Threshold Arbitrage

- If price < X → charge
- If price > Y → discharge
- Else → idle

---

## Strategy 2 — Rolling Lookahead

- Look ahead 12–24 hours
- Use simple forecast proxy
- Allocate SOC accordingly

---

## Strategy 3 — Perfect Foresight LP

Theoretical maximum revenue under constraints.

---

# 5. Perfect Foresight Optimization (LP)

## Objective

Maximize:

Sum over t of:
(p_t * y_t * Δ − p_t * x_t * Δ)
− degradation_cost

## SOC Dynamics

s_t = s_{t-1} + eta_c x_t Δ − (1/eta_d) y_t Δ

## Constraints

0 ≤ x_t ≤ P  
0 ≤ y_t ≤ P  
0 ≤ s_t ≤ E

Optional MILP constraint to prevent simultaneous charge/discharge.

---

# 6. Regime Tagging

For each day compute:
- Max price
- Mean price
- Std deviation
- % negative intervals
- % > $300 intervals

Label regimes:
- Scarcity
- High wind
- Volatile
- Normal

---

# 7. Risk & Performance Metrics

- Total revenue
- Revenue per MW
- Mean daily revenue
- Std dev daily revenue
- Max drawdown
- CVaR (95%)
- Spike capture rate
- Negative price capture rate
- Revenue concentration

---

# 8. Analysis Layer

Must answer:

- Which strategy wins by regime?
- Is uplift stable across years?
- Is performance spike-dependent?
- Sensitivity to regime shifts?

---

# 9. Repo Structure

```
gridlabs/
  configs/
  data/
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

---

# 10. Success Criteria

v1 succeeds if:

- Uplift exists across regimes
- Risk-adjusted returns improve
- Performance is not purely spike-driven

Failure is signal.

---

# 11. Timeline

Month 1:
- Data ingestion
- Battery model

Month 2:
- Strategies
- LP optimizer

Month 3:
- Risk metrics
- Regime tagging
- Comparative analysis

---

# Definition of Done

You can:

- Replay 3 years of ERCOT prices
- Compare strategies
- Quantify uplift
- Quantify downside risk
- Explain regime behavior clearly

---

GridLabs v1 — Conviction Engine
