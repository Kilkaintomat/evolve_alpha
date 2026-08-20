# Factor `43e18de5` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`88b7a847`; explore=`3c95b23f`; inspirations=`1701fb4e`, `4bfed465`

## Why this mutation
Increased the smoothing decay window to significantly lower signal turnover and penalized noisy intraday components by incorporating volatility-based scaling. These refinements prioritize signal persistence and risk-adjusted performance, addressing the identified failures in turnover regulation and martin_recency consistency.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (182.4) is very high, leading to a large turnover penalty. Increase the DECAYLINEAR window from 25 to 60+ to favor lower-frequency, more stable signals.
- [strategy_mutation][fragile][high]: The Martin ratio (-2.2) is negative, indicating drawdown issues. Introduce a volatility-scaling term using a longer-window realized vol (e.g., TS_STD(ret, 252)) to dampen exposure during high-volatility regimes.

## Concrete changes from the parent
1. **Increased the signal smoothing window to reduce churn and damp high-frequency noise; specifically adjusted DECAYLINEAR lookback from 25 to 75 bars.** — High turnover metrics directly penalize fitness via the turnover regularizer. Extending the decay window promotes signal persistence and lowers transaction costs, which is crucial for stabilizing long-only book performance.
2. **Introduced a long-window volatility normalization factor to suppress exposure to unstable assets; implemented as ZSCORE(1 / TS_STD(ret, 252)).** — Dampening volatility in high-dispersion regimes improves drawdown consistency and the Martin ratio, protecting the book from idiosyncratic shocks and regime shifts.

