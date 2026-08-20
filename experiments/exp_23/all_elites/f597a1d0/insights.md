# Factor `f597a1d0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9ac28948`; explore=`b4064f4c`; inspirations=`cdfeadf9`, `96d8b66c`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism and replacing the rigid Parkinson volatility gate with a linear scaling approach to mitigate current high style-correlation and improve recency-weighted fitness. These changes target the identified weaknesses in signal turnover and style crowding while leveraging proven momentum/microstructure logic.

## Insights used
- strategy_mutation: High turnover (97.1) penalizes fitness
- threshold_tuning: Parkinson volatility regime_gate (step 7) uses a hard ZSCORE(vol_proxy).clip(0, None)
- style_diversification: Style_max_corr (0.864) is high

## Concrete changes from the parent
1. **Implemented cross-sectional lead-lag by regressing residual returns against lagged market returns to reduce style crowding; specifically added `REGBETA(resid_ret, mkt.shift(1), 20)`.** — This introduces a novel alpha component that captures lead-lag relationships, helping differentiate the factor from simple momentum clones and improving style_max_corr.
2. **Replaced the hard Parkinson ZSCORE clip with a smoother linear sigmoid gate, and increased the final EMA smoothing from 5 to 12 days.** — This addresses the harmful high churn and rigid regime gating by providing more continuous, less reactive signal transitions, effectively lowering turnover costs.

