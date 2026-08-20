# Factor `ba5d0625` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`ff8096b7`; explore=`ad7dcd5f`; inspirations=`1870ab1e`, `c90bf3d6`

## Why this mutation
The current factor suffers from high turnover and sensitivity. By replacing the binary macro regime indicator with a tanh-smoothed trend and introducing a path-quality filter based on volatility-adjusted returns, we stabilize the ranking and increase persistence, directly targeting the high turnover penalty.

## Insights used
- [strategy_mutation][harmful][high]: Factor turnover (155.1 annualized) is high, significantly reducing fitness via turnover_reg (0.388). Increase EMA/TS_MEAN windows in vol_trend and trend_signal components to enforce slower, more persistent rankings.
- [policy_bias_optimization][fragile][medium]: The macro_regime multiplier introduces binary noise via np.sign. Replace with a smoother tanh(trend) function to allow gradual regime transitions and reduce signal spikes that increase turnover.
- [strategy_mutation][beneficial][high]: Introduce a path-quality filter by using drawdown or volatility-adjusted returns (e.g., TS_MEAN(ret)/TS_STD(ret)) to bias the ranking toward higher-quality trends.

## Concrete changes from the parent
1. **Replaced binary regime indicators (np.sign) with smoothed tanh-normalized trends (tanh(delta_126 / std_126)) to allow for gradual regime shifts.** — Binary signal shocks cause unnecessary portfolio churn. Tanh-based normalization provides a continuous, bounded regime weight that prevents extreme signal spikes.
2. **Added a path-quality volatility-adjustment (Sharpe-like ratio) to the trend signal component.** — Scaling momentum by its own volatility ensures that the factor allocates capital to high-conviction, low-volatility trends, which is critical for consistent PnL and reduced drawdowns.

