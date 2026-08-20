# Factor `0871ee5e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b304dd98`; explore=`83f2c47e`; inspirations=`a5e18336`, `06010277`

## Why this mutation
The previous volume-based signal failed due to extreme turnover and lack of residual alpha. This mutation introduces a multi-factor mechanism blending macro-regime conditioning (USDRUB trend) with microstructure-sensitive price-volume interactions to improve directional persistence.

## Insights used
- [strategy_mutation][harmful][high]: The volume-based anomaly (VMA60/V) suffers from high turnover (189.9) and poor RankIC (-0.0059). Replace this with a price-volume interaction mechanism, such as VWAP-deviation or volume-conditioned price reversals.
- [mechanism_design][beneficial][high]: The current factor lacks directional persistence (RankICIR -0.036). Introduce a macro-regime conditioning factor (e.g., interaction with USDRUB or brent trends) to stabilize the sign of the alpha.
- [turnover_optimization][rigid][high]: The raw factor autocorrelation is 0.53, suggesting excessive churn. Use DECAYLINEAR or EMA to smooth the factor signal and reduce turnover costs, which currently subtract 0.475 from fitness.

## Concrete changes from the parent
1. **Implemented a macro-regime interaction pattern using signal multiplication by market trend signs.** — Conditioning the factor on the sign of the USDRUB 60-bar trend stabilizes the alpha direction across different economic regimes, which was previously causing sign-flipping and low persistence.
2. **Integrated a VWAP-deviation micro-structure signal normalized by price.** — VWAP deviation effectively captures the intraday pressure from institutional execution, providing a more predictive signal than global volume trends while naturally capturing short-term microstructure frictions.
3. **Applied systematic temporal smoothing using DECAYLINEAR and cross-sectional ZSCORE normalization.** — These transformations reduce signal noise and turnover costs, directly addressing the high turnover regularizer observed in the parent, while ensuring the factor is robust to outliers.

