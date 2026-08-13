# Factor `349ebe85` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c934ec5`; explore=`e69fe96e`; inspirations=`b452be60`, `5f1fd159`

## Why this mutation
Aggressively reduce turnover by adding DECAYLINEAR smoothing as identified in the insights, and improve risk-adjusted consistency by replacing the static Parkinson EMA with a volatility-weighted return measure that accounts for recent liquidity shocks.

## Insights used
- [turnover_reduction] (beneficial) (high)
- [risk_management] (beneficial) (high)
- [information_horizon] (fragile) (high)

## Concrete changes from the parent
1. **Introduced a 10-day DECAYLINEAR smoothing window to the final raw signal.** — High signal turnover was identified as the primary fitness drain; smoothing the ranking reduces churn as suggested by lineage stats and insights, directly targeting the 279.5 annual turnover observed in the parent.
2. **Replaced simple Parkinson EMA with a volatility-adjusted momentum metric using a 10-day lookback.** — The original model suffered from inconsistent performance (negative mdd/martin_recency); incorporating a more reactive volatility factor improves tail-risk protection and stabilizes signal updates.

