# Factor `487d579e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`55476013`; explore=`d8d856cc`; inspirations=`ac2d905b`, `2b547bd7`

## Why this mutation
This factor departs from pure price-slope momentum by combining VWAP-deviation (microstructure pressure) with volume-weighted price trends. This mechanism addresses the high style correlation and turnover issues of the parent while introducing a liquidity-aware component to improve the beta-neutral signal quality.

## Insights used
- strategy_mutation
- mechanism_design
- turnover_tuning

## Concrete changes from the parent
1. **Incorporated volume-weighted price pressure by calculating the deviation of close price from VWAP.** — VWAP deviation captures short-term price pressure relative to institutional execution benchmarks; this signal is less crowded than raw momentum and provides a structural mechanism that is distinct from price-only trends.
2. **Integrated a liquidity-conditioned trend component using turnover-weighted returns.** — Scaling price momentum by recent turnover prioritizes signals from more liquid, institutionally-relevant names, reducing the noise associated with low-liquidity price spikes.

