# Factor `3030cd3c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`94989bd8`; explore=`3c394f58`; inspirations=`e241f6ae`, `34b7bb08`

## Why this mutation
Increased DECAYLINEAR window to reduce excessive turnover and introduced a rank-based volatility dampener to improve tail-risk management and stability. These changes address observed high churn (18.8x) and poor Martin ratio performance by smoothing signals and curbing volatility-driven outliers.

## Insights used
- High turnover (18.8 vs target <10) erodes fitness. Current DECAYLINEAR(60) is too responsive. Increase DECAYLINEAR to 120 or 150 to reduce churn and stabilize the ranking.
- The vol_dampener (hl_ratio/rolling mean) introduces extreme bias. It currently penalizes all high-volatility names equally. Replace with a rank-based dampener to prevent outlier weights.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 60 to 120 bars to lower signal turnover.** — High turnover (18.8) was eroding fitness; increasing the smoothing window reduces sensitivity to high-frequency noise and aligns turnover closer to the 10x target.
2. **Replaced the raw Parkinson-based volatility dampener with a rank-based dampener: RANK(vol_dampener).** — Replacing a raw ratio with a ranked version prevents extreme values from dominating the signal, improving robustness against volatility outliers.

