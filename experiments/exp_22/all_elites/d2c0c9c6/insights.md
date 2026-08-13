# Factor `d2c0c9c6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`56272745`; explore=`8f0f07cf`; inspirations=`92c58a5c`, `8549a8a1`

## Why this mutation
I am replacing the high-churn 10-bar DECAYLINEAR smoothing with a more robust 45-day EMA to significantly reduce signal turnover, and integrating a ZSCORE-based Parkinson volatility dampener to improve regime-adaptive scaling. These changes address the high turnover penalty observed in the lineage and improve the factor's stability in volatile market states.

## Insights used
- High signal turnover (111.9) significantly reduces fitness. Replace high-frequency components like 'overnight_drift' (20d EMA) with longer-horizon signals (60d-126d) to reduce rank autocorrelation and turnover costs.
- The Parkinson vol_dampener (20d) is highly volatile. Replace with a 60-day EMA or a range-based vol estimate to ensure stability in the cross-sectional ranking tails.
- High signal_turnover_ann (47.5) and low factor_autocorr_raw (0.941) indicate excessive churn.

## Concrete changes from the parent
1. **Increased signal smoothing from 10-day decay to 45-day EMA.** — Short-term smoothing (10 bars) was insufficient to dampen high-frequency noise, leading to excessive turnover. A 45-day EMA provides a more stable foundation for long-term alpha.
2. **Replaced short-term (20-day) Parkinson range dampener with a 60-day EMA.** — The 20-day Parkinson window was too reactive to local volatility spikes, causing erratic signal scaling. A 60-day window provides a calmer vol-adaptive scaling factor.

