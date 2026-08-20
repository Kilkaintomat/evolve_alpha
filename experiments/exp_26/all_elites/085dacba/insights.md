# Factor `085dacba` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`856b7297`; explore=`908c3363`; inspirations=`5b023ca6`, `a76e32d1`

## Why this mutation
I am replacing the high-churn price-pressure mechanism with a macro-conditioned lead-lag signal. By normalizing the signal with RANK and integrating a USDRUB trend filter, we dampen volatility-induced churn and improve signal consistency over diverse regimes.

## Insights used
- [strategy_mutation][beneficial][medium]
- [turnover_optimization][harmful][high]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Replaced the brittle close-vwap price pressure with a rank-normalized lead-lag interaction between market returns and individual stock performance.** — The previous pressure-based signal was too sensitive to intraday noise; rank-based cross-sectional normalization provides a more robust signal distribution that resists outliers.
2. **Integrated a macro-regime filter that scales the signal by the 20-day trend of USDRUB.** — This introduces structural regime-dependence, allowing the factor to adapt its risk-taking when FX trends suggest market instability, directly addressing the martin_recency issues.
3. **Increased signal smoothing by transitioning from a 10-bar EMA to a 30-bar DECAYLINEAR.** — Signal turnover was excessively high; extending the decay window reduces rank-churn, which lowers the turnover regularizer and improves overall net PnL.

