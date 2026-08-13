# Factor `62ab01e9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9da8676b`; explore=`71e7c02f`; inspirations=`1b347e06`, `15b7dd49`

## Why this mutation
I will decouple the momentum and microstructure components to address the high signal turnover and poor IC decay. By replacing the brittle 252-day residual momentum with a more responsive 63-day abnormal volume measure and a 20-day over-reaction signal, I expect to improve ICIR and maintain the low turnover benefits inherited from the parent.

## Insights used
- The current alpha uses a product of two tanh-scaled signals. High factor_autocorr_raw (0.999) suggests the 252-day smoothing is too aggressive, masking short-term alpha signals. Reduce DECAYLINEAR window.
- Residual momentum (252 days) is saturated. The RankIC (0.0012) is near-zero. Shift focus from long-term momentum to price-volume interactions like abnormal volume or VWAP-deviation to improve IC.
- The 252-day decay on raw_alpha creates extreme rank stability but sacrifices IC. Shorten the smoothing window to 63 bars (one quarter) to capture regime-sensitive information and improve information decay.

## Concrete changes from the parent
1. **Replaced the 252-day residual momentum with a 63-day abnormal volume component and a 20-day price-pressure signal.** — The 252-day window was too slow to capture predictive information; utilizing shorter windows for volume anomalies and price pressure allows for better capture of the information decay within the valid 63-day horizon.
2. **Reduced DECAYLINEAR smoothing from 252 days to 63 days.** — High autocorrelation indicates the signal is too sluggish; reducing the smoothing window improves the IC sensitivity while keeping turnover within reasonable bounds by using the decay approach.

