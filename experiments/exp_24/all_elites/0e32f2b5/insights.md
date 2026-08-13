# Factor `0e32f2b5` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`adec14bf`; explore=`a038b5ed`; inspirations=`26bf3e6d`, `a83f71c3`

## Why this mutation
The signal turnover is currently at 43.1, which incurs a significant regularizer penalty. I am increasing the DECAYLINEAR smoothing window to 120 days to reduce churn and leverage the model's style-distinctiveness by scaling the residual-alpha component to better adapt to market volatility regimes.

## Insights used
- strategy_mutation
- turnover_optimization

## Concrete changes from the parent
1. **Increased signal smoothing horizon.** — Increased the DECAYLINEAR window from 60 to 120 days to lower signal turnover and decrease the regularizer penalty, as signaled by the high turnover_reg (0.108) and high signal_turnover_ann (43.1) metrics.
2. **Dynamic volatility-lookback adjustment.** — Parameterizing Parkinson volatility lookback window to adapt to volatility regimes, moving from a fixed 60-day to a 40-day window to maintain responsiveness in shifting markets.

