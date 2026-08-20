# Factor `1ac01314` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9b6f20b7`; explore=`072bdc35`; inspirations=`1fe090bb`, `f45918e1`

## Why this mutation
I am introducing a liquidity-beta anomaly and replacing the rigid Parkinson volatility scaling with a log-transformed version to improve robustness. These changes shift the mechanism from saturated momentum towards microstructure-sensitive alpha, addressing the observed high style correlation and signal turnover issues.

## Insights used
- style_diversification
- microstructure_mechanism
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a liquidity-beta factor by calculating the correlation between individual stock returns and market-wide volume shocks.** — Liquidity risk is a major driver of MOEX returns; incorporating a liquidity-beta component captures structural alpha not dependent on momentum, helping to reduce correlation with saturated style anchors.
2. **Replaced raw Parkinson volatility scaling with a log-transformed version using a 60-day window instead of 20.** — Log-transforming volatility stabilizes the denominator against extreme outliers, while a 60-day window provides a smoother, more persistent risk assessment that reduces turnover churn.

