# Factor `ab09741c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4f692c89`; explore=`1d100009`; inspirations=`19fc8e7b`, `0adb6ea6`

## Why this mutation
I am replacing the overfitted macro-conditioned USDRUB trend component with a robust institutional volume-price divergence signal inspired by successful flow proxies. By shortening the excessive decay window and introducing non-linear rank-based signal normalization, the mechanism aims to increase responsiveness and signal-to-noise ratio, addressing the low rank_ic observed in previous iterations.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][fragile][medium]
- [policy_bias][neutral][low]

## Concrete changes from the parent
1. **Replaced exogenous macro-conditioning (USDRUB trend) with a rank-based institutional flow proxy.** — Exogenous macro signals are prone to regime-specific overfitting. Substituting this with return-volume correlation (a robust institutional interest measure) anchors the alpha in internal liquidity dynamics, which improves portability and robustness.
2. **Adjusted the signal smoothing decay window to a more responsive 30-bar period.** — The previous 60-bar window was too slow for microstructure alpha, resulting in poor responsiveness and lagged signal updates. Thirty bars provides a better balance between noise suppression and alpha capture.
3. **Implemented ZSCORE(RANK(turnover)) for robust volume normalization.** — Using raw volume or simple relative volume is noisy and prone to outliers. Rank-based normalization provides a distribution with predictable cross-sectional properties, ensuring the beta-neutral optimizer receives consistent inputs.

