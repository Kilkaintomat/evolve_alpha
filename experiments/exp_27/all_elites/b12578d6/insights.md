# Factor `b12578d6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`81ec65e2`; explore=`8686e5da`; inspirations=`5435b286`, `e883a301`

## Why this mutation
I am replacing the simple 20-day momentum with a multi-factor interaction that combines volume-pressure (microstructure), residualized return (idiosyncratic skill), and a 60-day trend quality metric. To improve the Martin ratio and address the turnover regularizer, I incorporate a 60-bar DECAYLINEAR smoothing window and Parkinson range volatility normalization.

## Insights used
- [strategy_mutation]
- [turnover_optimization]
- [mechanism_design]

## Concrete changes from the parent
1. **Replaced simple price-level momentum with a composite mechanism involving microstructure pressure, residualized returns, and trend-quality R-squared filters.** — Simple momentum is saturated; moving to a composite alpha source (combining microstructure pressure and idiosyncratic residualized returns) captures more alpha per unit of risk, while the R-squared filter improves trend consistency.
2. **Introduced Parkinson range normalization (high/low volatility) to modulate raw signals.** — Normalizing by the intra-day range (Parkinson) makes the factor robust to volatility spikes and prevents high-volatility junk from dominating the cross-sectional rank, which directly improves drawdown management (Martin ratio).
3. **Extended temporal smoothing using DECAYLINEAR(60) and ZSCORE cross-sectional stabilization.** — Increasing the lookback to 60 bars and using linear decay effectively reduces signal turnover and improves persistence for T+1 execution, mitigating the turnover regularizer penalty.

