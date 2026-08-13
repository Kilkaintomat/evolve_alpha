# Factor `d18e4eb5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1cd8c57a`; explore=`5cba73ae`; inspirations=`f2c5f967`, `96373d54`

## Why this mutation
The current model suffers from extreme signal churn and resulting turnover penalties due to the reliance on raw 1-day returns and short EMA spans. By integrating a 60-day Parkinson volatility normalization and a significantly longer 60-day EMA target, I am prioritizing structural stability and turnover reduction while preserving the core microstructure anomaly.

## Insights used
- [turnover_optimization][harmful][high]
- [parameter_tuning][rigid][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced short-window rolling volatility with 60-day Parkinson range volatility for normalization.** — Parkinson volatility (using High/Low) better captures intraday noise than Close-to-Close standard deviation. Using a 60-day window reduces sensitivity to short-term noise, stabilizing the signal and preventing regimes of high volatility from causing excessive rank churn.
2. **Increased signal smoothing EMA span to 60 days.** — The previous turnover regularizer penalty was excessively high (229.4). Extending the EMA span directly forces persistence, reducing annual gross turnover and improving the net fitness by minimizing trading costs.

