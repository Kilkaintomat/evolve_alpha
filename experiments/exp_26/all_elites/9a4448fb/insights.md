# Factor `9a4448fb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`db959d79`; explore=`5e0d4de5`; inspirations=`62a1979f`, `85a00c77`

## Why this mutation
The factor is currently too slow and saturated, suffering from high autocorrelation and turnover drag. I am replacing the tanh-bounded signal with a ZSCORE-based cross-sectional scaling to restore granularity, and significantly shortening the decay window to improve responsiveness and reduce IC decay.

## Insights used
- The signal is too sluggish (factor_autocorr_raw=0.982) due to the 150-day DECAYLINEAR. This leads to high turnover regularization (0.040). Reduce the decay window to 30-60 days to increase signal responsiveness.
- The tanh function in raw_signal (line 34) is saturating the signals, narrowing the cross-sectional ranking spread. Replace tanh with a direct scaling or ZSCORE to preserve more granular tail information.
- The market environment for these stocks changes faster; shorten the ADV window to 30 or 60 days to improve cross-sectional liquidity calibration.

## Concrete changes from the parent
1. **Replaced non-linear tanh saturation with ZSCORE to preserve cross-sectional tail granularity.** — Tanh squashes extreme values, which limits the factor's ability to differentiate between top and bottom performers; ZSCORE maintains linear relative distances across the cross-section, improving the ranking signal.
2. **Reduced signal decay window from 150 to 45 days and ADV calculation window to 30 days.** — Shortening the decay window enhances responsiveness to transient microstructure anomalies, while a faster ADV window ensures liquidity conditioning tracks current market conditions, reducing turnover drag.

