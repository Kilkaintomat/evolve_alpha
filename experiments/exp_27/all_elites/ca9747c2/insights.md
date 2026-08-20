# Factor `ca9747c2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`afa901a8`; explore=`a3c97a5c`; inspirations=`372753ca`, `4a0a303e`

## Why this mutation
I am replacing the saturated GTJA #10 logic with a liquid-market microstructure mechanism that uses return-volume divergence, specifically incorporating a return-weighted abnormal turnover ratio to capture liquidity-driven reversals. This addresses the style-saturation and excessive turnover of the parent by shifting to a more robust, price-volume interplay mechanism while utilizing decay-weighted smoothing to ensure signal persistence.

## Insights used
- Current momentum-volatility blend is style-saturated (style_max_corr=0.451). Replace TS_MAX(TS_STD) logic with price-volume interaction mechanism, such as abnormal volume (volume/SMA(volume, 60)) scaled by return to capture liquidity-based reversals.
- The turnover regularizer is high due to slow churn. Attempt to use decay-weighted moving averages (DECAYLINEAR) instead of TS_MAX to smooth transitions and lower annual turnover costs.
- Exploit price-volume divergence. Use volume-weighted price deviation from VWAP or abnormal turnover ratios instead of raw price-low positions.

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned reversal mechanism using abnormal turnover ratio scaled by the opposite of the return sign.** — Abnormal turnover (current volume relative to its 60-day trend) acting as a proxy for liquidity-driven information shocks allows for better tail discrimination, which directly addresses the low RankIC of the previous model.
2. **Replaced short-window TS_MAX logic with an EMA-based decay smoothing for signal construction.** — DECAYLINEAR or similar smoothing reduces the high signal churn observed in parent 1, thereby lowering the turnover regularizer and improving the long-term consistency of the signal.

