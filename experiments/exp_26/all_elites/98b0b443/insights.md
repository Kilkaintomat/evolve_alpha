# Factor `98b0b443` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`76236a91`; explore=`6cd84bd7`; inspirations=`0e39c4f6`, `e74ccd12`

## Why this mutation
The current mechanism is highly churn-prone (turnover_ann > 260) with inconsistent performance across time regimes (negative martin_recency). By introducing macro-regime filtering and extending the smoothing windows, we aim to lower signal turnover and stabilize performance, leveraging the insight that excessive high-frequency noise is currently degrading net fitness.

## Insights used
- High signal turnover (261.1) and low autocorr (0.188) indicate excessive churn. Increase smoothing windows (e.g., EMA from 30 to 60-120) to reduce costs and improve net fitness.
- The negative martin_recency (-3.826) suggests inconsistent performance across time regimes. Introduce a macro-regime filter (e.g., USDRUB or RUONIA trend) to deactivate the signal during unfavorable market regimes.

## Concrete changes from the parent
1. **Increased signal smoothing horizon by migrating from 30-bar EMA to 90-bar EMA.** — Reduces high-frequency noise and lowers the annual turnover regularizer, which is critical for turning the negative net PnL into positive territory.
2. **Introduced a regime-based signal filter using USDRUB volatility.** — By silencing the factor during periods of extreme FX volatility, we avoid regimes where local equity idiosyncratic alpha is masked by macro noise, directly addressing the poor martin_recency score.

