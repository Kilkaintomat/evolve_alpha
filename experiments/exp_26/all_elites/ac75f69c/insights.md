# Factor `ac75f69c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8c23c086`; explore=`8f6d4011`; inspirations=`729483c5`, `f2eadeff`

## Why this mutation
Acting on high signal turnover and poor Martin recency, I have integrated liquidity-conditioned microstructure filters and extended decay windows to improve signal stability. These changes preserve proven momentum mechanisms while structurally reducing the churn that currently penalizes the beta-neutral fitness.

## Insights used
- turnover_reduction
- microstructure_mechanism
- parameter_tuning

## Concrete changes from the parent
1. **Extended decay window for trend momentum to 252 days and synchronized liquidity filter to 120 days.** — Increasing the momentum window lowers signal turnover and aligns the conviction lookback with the liquidity regime, addressing the high factor churn observed in previous iterations.
2. **Incorporated turnover ratio as a conditioning weight for microstructure reversion.** — Weighting the close-to-vwap reversion signal by relative turnover ensures the mean-reversion alpha is activated only when liquidity conditions are supportive, reducing noise during quiet periods.

