# Factor `595e7fa7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4f6a1cd3`; explore=`0090882b`; inspirations=`2383335c`, `79051682`

## Why this mutation
The factor suffers from excessive signal turnover and high correlation with momentum styles. I introduce an overnight return feature to capture non-momentum microstructure alpha and increase the EMA smoothing window to significantly reduce turnover-related regularizer penalties.

## Insights used
- turnover_reduction
- mechanism_expansion
- style_diversification

## Concrete changes from the parent
1. **Increase EMA smoothing window to reduce signal turnover.** — Signal turnover was 36.7, creating a high regularizer penalty; increasing the EMA window from 10 to 25 reduces churn while preserving the signal's information horizon.
2. **Incorporate log-return gap (overnight return).** — Overnight returns (log(open/close_prev)) capture distinct microstructure information separate from intraday momentum, helping reduce style_max_corr with the momentum anchor.
3. **Refine liquidity metrics using Amihud and Corwin-Schultz.** — Decoupling liquidity shocks from momentum allows the factor to capture idiosyncratic microstructure frictions more cleanly, improving the Martin Recency score.

