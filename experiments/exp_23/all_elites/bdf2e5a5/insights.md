# Factor `bdf2e5a5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8a2b5977`; explore=`8d1469c7`; inspirations=`adc74e75`, `ea981f10`

## Why this mutation
I am introducing an overnight gap signal to capture microstructure-driven sentiment, which is less crowded than standard mean reversion, and applying a DECAYLINEAR smoothing to explicitly mitigate the turnover penalty. This hybrid approach combines the robust regime-adaptive volatility scaling of the parent with a new mechanism designed to improve the signal's information horizon.

## Insights used
- mechanism_refinement
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Introduced an overnight gap factor calculated as (open - shift(close, 1)) and normalized by volatility.** — Overnight price action often captures distinct liquidity and sentiment patterns compared to intraday movements, providing a less correlated alpha signal.
2. **Replaced simple TS_MEAN smoothing with DECAYLINEAR(20).** — DECAYLINEAR assigns higher weight to recent information, reducing lag compared to simple moving averages while better controlling for signal churn and turnover costs.

