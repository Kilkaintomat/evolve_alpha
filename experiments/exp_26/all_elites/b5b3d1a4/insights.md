# Factor `b5b3d1a4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`4a6086fc`; explore=`ff05fe68`; inspirations=`31e8b761`, `bbad8201`

## Why this mutation
I am introducing a multi-frequency microstructure model that combines VWAP pressure with a slower-moving volume-price correlation component. This hybrid approach addresses the high turnover of the parent by smoothing the signal while preserving the informative microstructure edge identified in the lineage.

## Insights used
- [mechanism_mutation][harmful][high]: Current signal turnover (43.3) is too high relative to autocorr (0.96), hurting fitness via turnover_reg (0.108).
- [strategy_mutation][harmful][high]: The RankICIR (-0.007) is negative.
- [parameter_tuning][fragile][medium]: The IC decay horizon of 1.0 indicates extremely short-lived information.

## Concrete changes from the parent
1. **Implemented a multi-frequency signal construction: combined a short-term microstructure pressure signal (Close/VWAP) with a longer-term volume-price correlation signal.** — High turnover in purely short-term signals penalizes fitness. By layering a 30-day correlation signal over a 5-day pressure signal, we increase the signal's persistence, reducing turnover while maintaining microstructure sensitivity.
2. **Applied cross-sectional ZSCORE to individual signal components before summation.** — Z-scoring ensures that components with different scales (e.g., price ratios vs. correlation coefficients) contribute equally to the final factor, preventing one component from dominating the ranking.

