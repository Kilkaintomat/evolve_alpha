# Factor `a769ec44` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f2d19a4d`; explore=`4d0098c4`; inspirations=`6fd08d88`, `42d2b8a1`

## Why this mutation
I am preserving the successful institutional flow component while addressing the turnover bottleneck and performance consistency by integrating a volatility-scaled decay mechanism and a smoothed macro-regime filter. This hybrid strategy targets the high turnover identified in lineage stats while stabilizing the alpha signal against market noise, aiming to restore RankICIR while maintaining net PnL gains.

## Insights used
- strategy_mutation: High turnover (174.7) significantly penalizes fitness. Strategy is too reactive to daily noise. Use slower EMA/DECAYLINEAR windows for the combined signal to increase rank autocorrelation and reduce turnover costs.
- strategy_mutation: Negative martin_recency (-1.575) suggests the strategy suffers from intermittent poor performance episodes. Introduce a volatility-scaling mechanism (e.g., divide by TS_STD of returns) to dampen signals during market instability.
- strategy_mutation: Introduce a path-quality filter using TS_RANK(120) of return volatility. Stocks with stable, non-lottery price paths often outperform in long-only books, improving the sortino ratio.

## Concrete changes from the parent
1. **Implemented volatility-based signal dampening by scaling the composite alpha by the inverse of returns' rolling standard deviation; specifically used 1 / (TS_STD(ret, 60) + 1e-6).** — This reduces signal exposure during high-volatility regimes where alpha is often dominated by transient noise, directly addressing the poor performance consistency observed in the martin_recency metric.
2. **Introduced a path-quality filter based on the cross-sectional rank of historical volatility; specifically added TS_RANK(TS_STD(ret, 60), 120).** — Favoring stocks with more stable, lower-volatility price paths in the past 120 bars helps avoid the 'lottery ticket' stocks that often drive large drawdowns in long-only portfolios.
3. **Increased the momentum decay window and smoothed the macro-regime filter; transitioned from 120-day decay to 180-day for momentum.** — Lengthening the memory of the signal improves rank autocorrelation and lowers book turnover, which is essential given that the current signal churn is excessively penalizing the fitness score.

