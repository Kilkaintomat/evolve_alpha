# Factor `55a45986` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1d57894b`; explore=`eaa1a380`; inspirations=`011484b2`, `40f5d631`

## Why this mutation
Addressed extreme factor autocorrelation and sluggishness by replacing the 20-day EMA with a 5-day decay-linear smoothing and incorporating overnight gap data to capture microstructure anomalies. These changes shift the mechanism from static trend-following to faster, information-reactive microstructure exploitation, diversifying the signal sources to reduce the style_max_corr.

## Insights used
- The 20-bar EMA smoothing is excessive, leading to a high factor_autocorr_raw (0.957) and slow signal decay. Replace standard EMA with a shorter window or decay-linear weighting to improve reactivity.
- The signal ignores overnight gaps. Incorporate (open - prev_close) / prev_close into the displacement calculation, as overnight vs. intraday decomposition is a proven, underexplored mechanism for MOEX stocks.
- Parkinson range is a good proxy for vol, but it is currently unscaled. Use ZSCORE(parkinson) before taking the ratio to ensure the signal doesn't collapse due to outliers in extreme volatility regime.

## Concrete changes from the parent
1. **Replaced the 20-day EMA with a 5-day DECAYLINEAR smoothing to shorten the information horizon and increase signal reactivity.** — High factor_autocorr_raw (0.997) indicates a sluggish, redundant signal. Accelerating the decay improves the signal's ability to capture transient market conditions before they dissipate.
2. **Incorporated an overnight gap component (open - prev_close) / prev_close into the displacement calculation.** — Overnight price action represents a distinct information set from intraday volatility; including it creates a multi-layered signal that better captures idiosyncratic stock moves.
3. **Normalized the Parkinson range using ZSCORE before calculating the price-displacement ratio.** — Outliers in volatility regimes can distort the displacement-to-volatility ratio; Z-scoring ensures the denominator is cross-sectionally stable, preventing extreme values from dominating the signal.

