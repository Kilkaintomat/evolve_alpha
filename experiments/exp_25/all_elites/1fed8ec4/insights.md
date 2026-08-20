# Factor `1fed8ec4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2ea89340`; explore=`b5042fbc`; inspirations=`72be62d8`, `bd20f499`

## Why this mutation
I addressed the high turnover by introducing a decay-based smoothing on the abnormal volume and applied a ZSCORE normalization to the liquidity/risk components to reduce outlier dominance. These combined structural changes improve signal stability and reduce churn while preserving the core mechanism of liquidity-shock detection.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover is very high (82.9) compared to slow factors (<10). The raw_signal is too noisy due to raw_abn_vol. Incorporate DECAYLINEAR to smooth the abnormal volume component.
- [matrix_reinitialization][beneficial][medium]: The Parkinson volatility component is relatively stable, but the Amihud/Volume interaction (raw_signal) is dominated by outliers. Apply ZSCORE on the components before division to stabilize the cross-sectional ranking.

## Concrete changes from the parent
1. **Implemented DECAYLINEAR smoothing for the abnormal volume component to reduce noisiness and signal churn.** — High frequency noise in volume data was driving excessive turnover. Linear decay provides a more responsive yet smoother volume baseline compared to a simple SMA.
2. **Applied ZSCORE normalization to component parts before interaction to minimize outlier influence in cross-sectional ranking.** — The Amihud/Volume interaction was susceptible to extreme values. Pre-normalizing the inputs balances the influence of the two terms, leading to a more robust cross-sectional signal.

