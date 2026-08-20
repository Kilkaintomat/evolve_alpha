# Factor `f7e1956d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`63cc1482`; explore=`e01d99ff`; inspirations=`88afc093`, `3439c8da`

## Why this mutation
The current residual momentum mechanism suffers from excessive turnover and low IC. I am replacing the noisy volume-scaled residual return with a combination of price-volume divergence (VWAP-to-Close ratio) and a volatility-adjusted momentum signal to filter out lottery stocks, while using EMA for smoothing to curb signal churn.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_design][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced high-churn residual return with a microstructure price-volume divergence indicator (VWAP/Close - 1).** — Residual returns based on market beta estimation are often too noisy; VWAP-to-Close divergence captures institutional order flow pressure more directly, which is more robust as a signal.
2. **Implemented EMA smoothing (window 30) and volatility-adjusted momentum.** — EMA smoothing significantly reduces turnover by penalizing rapid signal flipping, and volatility adjustment (Parkinson range) filters out high-volatility, low-information stocks that often degrade RankIC.

