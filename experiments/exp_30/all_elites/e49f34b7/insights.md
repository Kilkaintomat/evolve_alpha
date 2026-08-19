# Factor `e49f34b7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`48bc6f91`; explore=`2ac23c54`; inspirations=`62137944`, `958ea781`

## Why this mutation
The previous mechanism suffered from high turnover and noise due to simple EMA reversion and volatile Parkinson scaling. I am introducing a more stable Price-Volume microstructure signal (Close/VWAP) combined with a 120-bar decay window to reduce churn, while incorporating an overnight gap feature to capture structural liquidity patterns.

## Insights used
- turnover_reduction: Signal turnover is excessive (591.9), driving a massive penalty. The 60-bar EMA reversion is too volatile. Replace EMA with a DECAYLINEAR or increase the lookback period to stabilize the ranking.
- strategy_mutation: Current residual momentum/reversion is a saturated style. Introduce a PRICE-VOLUME mechanism like volume-weighted price deviation (close/vwap) to capture microstructure inefficiencies instead of pure return reversals.
- mechanism_discovery: The current alpha lacks a temporal edge. Incorporate an overnight gap feature (open/close ratio) to exploit the daily structural liquidity pattern distinct from the 250-bar residual momentum.

## Concrete changes from the parent
1. **Implemented a Price/VWAP deviation signal smoothed by a 120-bar DECAYLINEAR filter.** — Moving from raw return reversion to price-vs-vwap deviation captures persistent microstructural inefficiencies while the longer decay window significantly lowers churn and the turnover penalty.
2. **Added an overnight gap (Open/Close shift) feature to the alpha signal.** — Overnight gaps provide a distinct, non-correlated source of alpha compared to intraday momentum, improving signal diversity and reducing reliance on saturated style factors.
3. **Normalized the alpha signal using ZSCORE cross-sectionally.** — Ensuring the factor has zero mean and unit variance per bar stabilizes the long-only book ranking and prevents extreme position drift, improving Sharpe.

