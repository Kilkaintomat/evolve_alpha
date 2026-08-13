# Factor `4c274e5f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b37f8fc3`; explore=`04eb3115`; inspirations=`25844ca2`, `332284ef`

## Why this mutation
I am combining the structural robustness of the Parkinson volatility scaling with a refined macro-interaction mechanism to improve drawdown consistency. By replacing the unstable hard sign() function with a smoother tanh transform and extending smoothing windows, I aim to reduce excessive turnover while capturing macro-driven drifts.

## Insights used
- High factor_autocorr_raw (0.937) and significant turnover_reg (0.169) indicate excessive signal persistence.
- The macro_regime multiplier uses a hard sign() function on USDRUB trends, causing binary, unstable signal flips.
- The signal_turnover_ann (79.4) is inefficient given the RankIC (0.0126). Increase EMA smoothing windows (e.g., from 60 to 120+) on gap_signal and raw_signal to improve factor_autocorr_raw.

## Concrete changes from the parent
1. **Replaced hard sign-flipping with a smooth tanh-based macro-regime scaling factor.** — Hard binary triggers induce excessive turnover and instability. A tanh-based transformation allows for a differentiable, smooth regime-switching logic that is more robust to noise.
2. **Increased EMA smoothing windows on gap and trend components to 120 days.** — Longer smoothing windows reduce signal churn (turnover), directly addressing the high autocorrelation and improving trade-cost efficiency while maintaining structural alpha capture.
3. **Re-integrated Parkinson-range volatility scaling as a dampening layer.** — Volatility-based normalization provides a structural filter against high-volatility regimes, improving drawdown resilience compared to unscaled signals.

