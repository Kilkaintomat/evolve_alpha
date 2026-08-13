# Factor `3e66429d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7a2e97e7`; explore=`6788978b`; inspirations=`4a4408bd`, `7d4f9eaa`

## Why this mutation
I am introducing a non-linear interaction between VWAP pressure and abnormal volume exhaustion to better identify high-conviction liquidity reversals, while maintaining the macro-conditioning structure. By replacing the linear product with signed power normalization and adjusting the smoothing window, I aim to stabilize the signal's predictive edge while reducing excessive turnover that has previously hurt fitness.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [turnover_tuning][fragile][medium]

## Concrete changes from the parent
1. **Incorporated abnormal volume as a non-linear liquidity filter to identify exhaustion regimes.** — Liquidity-linked signals are more robust when conditioned on relative volume; using an abnormal volume ratio acts as a filter to ignore noise in low-liquidity bars, which helps stabilize the ranking for the long-only book.
2. **Applied SIGNEDPOWER to signal components to capture non-linear sensitivity.** — Standard linear products often fail to distinguish between moderate and extreme stress; SIGNEDPOWER (power of 0.5) ensures that large deviations are weighted significantly but not explosively, protecting the signal from outlier-driven rank volatility.
3. **Expanded the smoothing window from 60 to 90 bars while using DECAYLINEAR.** — The high turnover regularizer penalty suggested the signal was too reactive; stretching the smoothing window reduces high-frequency noise and lowers the turnover regularizer, directly improving the Martin ratio.

