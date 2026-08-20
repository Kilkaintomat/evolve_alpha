# Factor `d171af35` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`6fdaac26`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
This mutation preserves the intraday microstructure core (VWAP pressure) while aggressively addressing turnover and signal stability through a 60-bar liquidity-weighted EMA smoothing. By incorporating a relative turnover ratio, we break the style correlation with simple momentum and force the model to focus on liquidity-conditioned mean reversion.

## Insights used
- [turnover_optimization]
- [mechanism_diversification]
- [alpha_decay_adjustment]

## Concrete changes from the parent
1. **Implemented a liquidity-weighted moving average for the alpha signal to reduce high-frequency noise and signal turnover.** — High turnover was the primary drag on fitness (910.3). By smoothing the alpha over 60 bars using an EMA and weighting it by relative turnover, we stabilize the ranking and reduce the transaction cost penalty.
2. **Added a liquidity-conditioned reversal mechanism based on the Amihud-like ratio of price pressure to daily turnover.** — Simple price-based reversal factors are style-crowded (0.792 corr). Conditioning on the turnover ratio creates a mechanism that specifically targets liquidity-frictional anomalies, diversifying the signal away from standard momentum families.

