# Factor `371e8cfc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`216a4d6e`; explore=`ea34bd0e`; inspirations=`c1e1f625`, `55e4bfdf`

## Why this mutation
This implementation replaces the rigid IMOEX-based skewness model with a robust, multi-scale microstructure signal combining Corwin-Schultz-like volatility range metrics and volume-price flow. By utilizing EMA for smoothing and ZSCORE for cross-sectional normalization, we address the harmful turnover and volatility issues identified in lineage.

## Insights used
- strategy_mutation
- turnover_regularization
- policy_bias
- new_mechanism

## Concrete changes from the parent
1. **Implemented a multi-scale microstructure signal replacing benchmark skewness with a combination of price range volatility and volume-adjusted price flow.** — The original benchmark-dependent model lacked residual predictive power; liquidity-based microstructure metrics provide a structural, regime-independent source of alpha.
2. **Applied ZSCORE normalization across the cross-section per bar.** — ZSCORE enforces cross-sectional dispersion and eliminates extreme outliers, ensuring the ranking consistently separates the top and bottom tails, which is crucial for the long-only book.
3. **Used EMA and DECAYLINEAR to smooth signal inputs and output.** — Previous models suffered from high turnover (92.7) and high regularizers; smoothing reduces unnecessary churn and aligns the signal with the information decay horizon.

