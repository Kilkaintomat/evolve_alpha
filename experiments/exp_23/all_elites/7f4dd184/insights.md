# Factor `7f4dd184` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`775da7c4`; explore=`1f7eed36`; inspirations=`28d7400d`, `57ad5356`

## Why this mutation
I am combining the microstructure focus of the liquidity-weighted VWAP-close signal with the stable price-range discovery from the parent, while adding overnight gap dynamics to capture sentiment shifts. The structural change to ZSCORE normalization and increased smoothing (60-day) addresses the high turnover and instability observed in the parent lineage.

## Insights used
- [strategy_mutation] (beneficial) (high): The current signal uses simple relative price position within range. Introduce liquidity-weighted price pressure by interacting 'vol_ratio' with 'vwap' vs 'close' deviations to capture microstructure-driven exhaustion.
- [policy_bias] (fragile) (medium): Style correlation (0.739) is elevated. Replace 'ZSCORE' with a rank-based normalization or a neutralizer against the 'market_ret' to lower style crowding.
- [strategy_mutation] (beneficial) (medium): The factor ignores overnight gaps. Incorporate 'open' vs 'prev_close' returns to capture overnight sentiment, which often counters the intraday price-range signal, improving RankIC.

## Concrete changes from the parent
1. **Integration of overnight sentiment and microstructure-weighted price range.** — Combining the overnight gap (open/prev_close) with intraday price exhaustion (vwap-close) creates a more robust signal that accounts for both overnight news and intra-day liquidity-driven flow, which reduces the reliance on single-anomaly patterns.
2. **Increased signal smoothing and rank-based normalization.** — Moving from EMA-10 to DECAYLINEAR-60 smoothing significantly reduces signal turnover and rank autocorrelation, helping to mitigate the turnover regularizer penalty. ZSCORE normalization over the cross-section helps manage style crowding compared to raw scaling.

