# Factor `846c4ae8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8905b1ba`; explore=`3ddcf550`; inspirations=`4823b4ba`, `3fe097a8`

## Why this mutation
The factor currently suffers from high signal churn and inconsistent performance, as evidenced by signal_turnover_ann (128.4) and negative Martin_recency (-4.785). To improve consistency and reduce costs, I am increasing the smoothing decay window to improve persistence, integrating a macro-tilt to capture systemic risk, and employing ZSCORE normalization to balance the contribution of different microstructure mechanisms.

## Insights used
- High signal turnover (128.4) penalizes fitness significantly. Current decay of 5 bars is too low for a noisy microstructure signal.
- Factor autocorrelation (0.698) is too low for optimal turnover. Increase DECAYLINEAR window from 5 to 20 to improve signal persistence and reduce transaction costs.
- The signal lacks a macro-tilt. Incorporate USDRUB or BRENT returns as a conditioning factor to capture systematic risk exposure differences between names.

## Concrete changes from the parent
1. **Increased signal smoothing and persistence by lengthening the DECAYLINEAR window from 5 to 20 bars.** — Lengthening the smoothing window reduces high-frequency noise and lowers annual turnover costs, directly addressing the penalty caused by the current high turnover (128.4) and improving signal persistence.
2. **Integrated a macro-conditioning mechanism using the 20-day USDRUB return trend.** — Conditioning the factor on the USDRUB trend introduces a systematic risk perspective, helping the model distinguish between idiosyncratic microstructure anomalies and macro-driven price movements.
3. **Switched from RANK-based summation to ZSCORE-based normalization for composite components.** — ZSCORE normalization ensures that large outliers in microstructure signals (like Amihud spikes) are appropriately capped, preventing them from dominating the cross-sectional ranking and causing excessive turnover.

