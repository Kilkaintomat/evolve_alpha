# Factor `5798199d` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`72ecccde`; explore=`7e1614de`; inspirations=`7163e5d4`, `cef95fbe`

## Why this mutation
The current signal has high turnover which penalizes fitness. I am increasing the smoothing windows (DECAYLINEAR) from 60 to 120 and adding a trailing drawdown-aware volatility scaling factor to reduce churn and improve consistency.

## Insights used
- High signal turnover (249.4) severely penalizes fitness (turnover_reg: 0.624). Increase DECAYLINEAR windows for momentum (60) and vol_proxy (40) to 100+ to improve rank autocorrelation and reduce costs.
- The negative Martin ratio (-3.895) indicates inconsistent performance or deep drawdowns. Replace static volatility normalization with a trailing drawdown-aware scaling factor to penalize names with high recent peak-to-trough losses.

## Concrete changes from the parent
1. **Increased temporal smoothing windows by doubling DECAYLINEAR parameters (60 -> 120, 40 -> 80).** — This reduces signal high-frequency noise and lowers turnover, directly addressing the turnover regularizer penalty.
2. **Implemented a drawdown-aware volatility scaling factor using TS_MAX(close, 252).** — By scaling the signal by the inverse of distance-to-high, we penalize names with high recent drawdowns, improving the Martin ratio and signal stability.

