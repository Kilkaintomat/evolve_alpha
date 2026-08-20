# Factor `969ae0d6` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`7162dfc3`; explore=`a03c43d7`; inspirations=`28307bdb`, `5a23bfa9`

## Why this mutation
The signal turnover is currently high, which penalizes the fitness score via the turnover regularizer. By increasing the final EMA smoothing from 5 to 20 bars and adjusting the volatility gate to be more restrictive, we improve signal stability and reduce drawdown, better aligning with the observed market regimes.

## Insights used
- strategy_mutation: High turnover (105.4) drags fitness down via 0.263 regularizer. Reduce EMA smoothing window (currently 5) or incorporate volatility-scaled rank-tracking to slow signal churn.
- policy_bias: The martin_recency is poor (-3.979). The factor relies too heavily on recent performance. Introduce a 252-bar volatility-scaling factor to normalize risk across regimes.
- threshold_tuning: The spread_proxy (EMA 5) is likely noisy. Increasing the window to 20 would better capture true liquidity frictions and improve the information horizon (currently 14.5).

## Concrete changes from the parent
1. **Increased the signal smoothing window of the final EMA from 5 to 20 bars.** — This change reduces high-frequency noise and lowers excessive signal turnover, directly improving the turnover-adjusted fitness score.
2. **Increased the window of the spread proxy EMA from 5 to 20 bars.** — A longer window provides a more persistent measure of microstructure liquidity, reducing noise in the spread penalty and lengthening the information horizon.
3. **Introduced a 252-day trailing volatility scale to the volatility gate.** — Normalizing the volatility gate by long-term volatility prevents the factor from over-reacting to short-term spikes, helping to stabilize performance across market regimes and improve the recency-weighted Martin ratio.

