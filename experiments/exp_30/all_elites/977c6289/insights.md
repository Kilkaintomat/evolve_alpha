# Factor `977c6289` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`769bd7b3`; inspirations=`f409f5c4`, `5d94029f`

## Why this mutation
This model integrates short-term volume-price interaction to replace the rigid, high-churn cumulative price logic of the parents. By combining overnight return gaps with intraday liquidity metrics (VWAP deviation), we aim to capture alpha while reducing turnover regularizer costs and improving beta-residual performance.

## Insights used
- turnover_reduction
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Introduced an overnight gap factor (open relative to previous close) as a proxy for overnight sentiment reversal.** — Overnight gaps often represent overreactions to news. Measuring the gap relative to the previous day's return helps identify short-term mean reversion, which is a structural anomaly distinct from pure price momentum.
2. **Incorporated a VWAP-to-close deviation metric normalized by volatility.** — Comparing closing prices to the VWAP captures intraday buying/selling pressure. Normalizing this by daily volatility allows the factor to be more robust across different volatility regimes, improving the RankIC.

