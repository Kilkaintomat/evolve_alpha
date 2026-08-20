# Factor `b102f173` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`76236a91`; explore=`6cd84bd7`; inspirations=`0e39c4f6`, `e74ccd12`

## Why this mutation
The parent program suffers from excessive turnover and low autocorr, which kills net fitness despite decent informational skill. I am extending the smoothing window to 120 bars to lower turnover and incorporating a macro-regime filter (USDRUB volatility) to improve performance consistency across time, addressing the negative martin_recency.

## Insights used
- [strategy_mutation][beneficial][high]: High signal turnover (261.1) and low autocorr (0.188) indicate excessive churn. Increase smoothing windows (e.g., EMA from 30 to 60-120) to reduce costs and improve net fitness.
- [policy_bias][beneficial][high]: The negative martin_recency (-3.826) suggests inconsistent performance across time regimes. Introduce a macro-regime filter (e.g., USDRUB or RUONIA trend) to deactivate the signal during unfavorable market regimes.

## Concrete changes from the parent
1. **Increased EMA smoothing span and added a macro-regime gate.** — Extending the EMA window from 30 to 120 significantly reduces signal churn (turnover), while the macro gate (USDRUB variance) prevents trading during regime shifts where the strategy historically loses money.

