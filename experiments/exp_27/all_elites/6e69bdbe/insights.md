# Factor `6e69bdbe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`646b3b32`; explore=`761389d7`; inspirations=`96d34d3c`, `aedaa0f4`

## Why this mutation
The mutation addresses high signal turnover and noise by incorporating a 20-day EMA-based smoothing mechanism and replacing raw volume with turnover ratios to improve cross-sectional liquidity normalization. These changes stabilize the signal, reduce execution costs, and directly address the identified harmful patterns in the parent models.

## Insights used
- turnover_optimization
- signal_smoothing
- strategy_mutation

## Concrete changes from the parent
1. **Replaced raw volume with turnover ratio and applied a 20-bar EMA smoothing to the factor.** — Using turnover (volume/shares outstanding) removes market-cap bias, while 20-bar smoothing reduces daily rank churn, lowering the turnover regularizer which caused poor fitness in previous iterations.
2. **Implemented a cross-sectional interaction between price pressure (close/vwap) and liquidity-normalized volume.** — This mechanism captures liquidity-driven price pressure more effectively than simple price-volume correlation, improving the alpha signal's predictive horizon.

