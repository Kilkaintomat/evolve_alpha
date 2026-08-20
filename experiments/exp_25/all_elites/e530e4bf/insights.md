# Factor `e530e4bf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f7a1ba87`; explore=`cd4c1b68`; inspirations=`975c4f25`, `d59bed17`

## Why this mutation
I addressed the excessive persistence by shortening the smoothing window and introduced a more dynamic regime indicator based on USDRUB trends rather than static correlation. These changes aim to balance signal responsiveness with turnover control while better capturing macro-regime interactions.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive persistence (autocorr 0.997). The current DECAYLINEAR(60) is too slow. Reduce the decay window to 5-10 bars to capture short-term microstructure shifts and improve turnover efficiency.
- [policy_bias][harmful][high]: The macro_sensitivity (CORR(ret, usdrub, 30)) is static and poorly correlated with forward performance. Replace this with a dynamic regime indicator using the trend of USDRUB (e.g., DELTA(USDRUB, 20)).
- [threshold_tuning][beneficial][medium]: Amihud-inspired illiquidity (h-l)/value is highly noisy. Standardize this metric across the cross-section using ZSCORE before ranking to prevent outliers from dominating the weight allocation.

## Concrete changes from the parent
1. **Reduced smoothing window and replaced static correlation with a directional trend regime indicator; specifically changed DECAYLINEAR window from 60 to 10 and switched macro_sensitivity from 30-day CORR to 20-day DELTA of USDRUB.** — High persistence metrics and poor regime-correlation suggest the old model was too slow and static. Shortening the window improves reactivity, while using a price trend directly (DELTA) provides a clearer signal for macro-regime shifts.
2. **Standardized the illiquidity penalty using cross-sectional ZSCORE to mitigate outlier dominance.** — Original illiquidity measures (h-l)/value are prone to extreme outliers in low-volume names. Applying ZSCORE ensures the penalty is relative to the current cross-sectional distribution, creating a more robust signal.

