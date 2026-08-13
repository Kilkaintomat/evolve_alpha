# Factor `268c61e7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8723f1ad`; explore=`9065ef9d`; inspirations=`b0bd85d0`, `435ad55b`

## Why this mutation
I addressed the high-turnover, low-predictivity issues of the legacy correlation-based momentum by shifting to a microstructure-based signal (Amihud illiquidity) conditioned by macro-context (USDRUB). By utilizing continuous ZSCORE normalization and EMA smoothing, the signal reduces churn and increases stability, directly addressing the identified fragile patterns.

## Insights used
- [mechanism_design] (high): The current factor is too reactive... Shift from high-frequency correlation to longer-term structural trends or macro-interactions.
- [parameter_tuning] (high): The boolean logic... creates a binary rank, causing high signal churn... Use continuous ranking via ZSCORE or monotonic functions.
- [signal_smoothing] (medium): Factor_autocorr_raw is 0.508... Apply EMA or DECAYLINEAR smoothing to the output matrix to increase information horizon and reduce turnover costs.

## Concrete changes from the parent
1. **Replaced high-frequency correlation price-volume logic with a macro-conditioned Amihud illiquidity proxy.** — Illiquidity premiums are structurally persistent and less prone to the rapid decay observed in pure price-correlation momentum. Conditioning by USDRUB provides macro context, helping the model navigate different market regimes.
2. **Implemented continuous ranking and exponential smoothing to replace binary thresholding.** — Binary signal thresholds lead to high rank-churn and low predictive power. Continuous ZSCORE normalization combined with EMA smoothing stabilizes the signal, significantly reducing transaction costs from excessive turnover.

