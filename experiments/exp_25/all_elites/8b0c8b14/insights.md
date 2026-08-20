# Factor `8b0c8b14` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77a86814`; explore=`b97ece66`; inspirations=`15b7dd49`, `a795b88c`

## Why this mutation
The current mechanism is burdened by high turnover and suboptimal RankIC. I am integrating exogenous macro-context (RUONIA) to capture rate-sensitive trends and replacing the brittle DECAYLINEAR smoothing with a longer EMA to reduce turnover, while introducing mean-reversion via price-to-mean deviation.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][low]

## Concrete changes from the parent
1. **Integration of exogenous macro-context (RUONIA) as a trend-following tilt.** — Integrating RUONIA correlation provides a cross-asset signal that is fundamentally different from pure price-volume metrics, improving the alpha's robustness to different interest rate regimes.
2. **Replacement of DECAYLINEAR with EMA(150) for turnover reduction.** — A longer EMA window reduces high-frequency churn and aligns the signal decay with the 126-bar performance horizon, directly addressing the excessive turnover penalty observed in the lineage.
3. **Introduction of mean-reversion via ZSCORE(close/TS_MEAN(close, 20)).** — Adding a relative price component introduces a mean-reverting edge that complements the existing trend/divergence signal, improving RankIC by capturing short-term exhaustion.

