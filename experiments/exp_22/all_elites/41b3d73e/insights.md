# Factor `41b3d73e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c13bf00c`; explore=`27333dbc`; inspirations=`c6b6217f`, `659866b0`

## Why this mutation
The current factor suffers from high signal lag (autocorr 0.967) and excessive turnover regularizer penalties. I am introducing a microstructure-based Amihud ratio to replace redundant components, while implementing a regime-aware volatility filter to improve tail stability and martin_recency.

## Insights used
- Factor is overly slow (autocorr 0.967) and penalized by turnover_reg (0.118). Reduce EMA window or use shorter-term components to decrease signal lag and improve sensitivity.
- The 90-day DECAYLINEAR trend is redundant with 252-day dist_to_high. Replace one with a liquidity-based factor (e.g., Amihud or turnover-ratio) to reduce style correlation (0.698).
- Martin_recency is poor (-2.889), suggesting performance is not consistent across blocks. Replace static 252-day vol scaling with a regime-aware volatility filter to improve stability.

## Concrete changes from the parent
1. **Replaced the 90-day trend signal with an Amihud-based liquidity factor.** — The original 90-day trend was redundant with other long-horizon indicators. Replacing it with a liquidity premium indicator (Amihud) captures microstructure-based risk premia, lowering style correlation.
2. **Switched from a static 252-day volatility scaler to a dynamic 60-day EMA volatility filter.** — Static scaling fails during changing market regimes. A faster, rolling EMA-based filter allows the factor to dynamically dampen volatility in high-risk regimes, improving the sortino and Martin ratio.
3. **Reduced the final EMA smoothing from 20 bars to 10 bars.** — The signal was too slow (autocorr ~0.97). Shortening the smoothing window improves sensitivity to incoming price changes, reducing the lag and potentially improving RankIC while staying within turnover constraints.

