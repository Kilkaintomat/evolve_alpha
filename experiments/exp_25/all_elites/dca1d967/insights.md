# Factor `dca1d967` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`baf48999`; explore=`5625b1f8`; inspirations=`8253c0c7`, `ec3b8894`

## Why this mutation
The new mechanism combines a price-volume interplay with a longer-term liquidity focus, replacing the high-churn short-term momentum of the parent. By using the Parkinson range volatility normalized by turnover, we capture microstructure anomalies while building a more stable, lower-turnover signal.

## Insights used
- [strategy_mutation][harmful][high]: Current mechanism is a simple RSI-like price reversal signature.
- [turnover_optimization][rigid][high]: The 6-bar window is too short, causing high turnover.
- [mechanism_expansion][fragile][medium]: The factor relies solely on close price returns. Incorporate 'turnover' or 'vwap'.

## Concrete changes from the parent
1. **Shifted to a 60-bar lookback window to reduce signal churn and transaction costs.** — High turnover was a significant detractor in the parent models; a 60-bar window aligns better with market cycles and improves signal persistence.
2. **Implemented a Parkinson volatility proxy normalized by daily turnover to capture microstructure friction.** — This moves away from pure return-based reversal toward liquidity risk, which is less crowded and offers a more robust edge.

