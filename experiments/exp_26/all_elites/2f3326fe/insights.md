# Factor `2f3326fe` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`41af55b2`; explore=`5246652a`; inspirations=`2d91b5c2`, `124498e7`

## Why this mutation
Refined the signal components by using cross-sectional ZSCORE for all inputs before summation, ensuring equal contribution regardless of scale, and introduced a non-linear thresholding approach to the macro-gate to prevent aggressive signal discarding. These adjustments target the excessive turnover and suboptimal recency identified in the lineage, aiming to improve both the Martin recency and signal quality.

## Insights used
- The macro_gate (FX/Brent trend) reduces factor activity during volatile macro periods, but its simple RANK subtraction is too aggressive, potentially discarding signal prematurely. Adapt the thresholding to be non-linear.
- Turnover (126.5) is high, significantly reducing net fitness via turnover_reg (0.316). Increase EMA smoothing or apply a stronger decay to the raw_signal to improve rank_autocorr_raw (currently 0.763).
- The current signal weights (0.4, -0.3, 0.3) are hand-tuned. Apply a cross-sectional ZSCORE to individual components before summation to ensure equal contribution regardless of component scale.

## Concrete changes from the parent
1. **Implemented a non-linear, soft-thresholding macro-gate using a sigmoid-like transformation instead of simple ranking.** — Simple ranking subtraction prematurely discards signal during moderate market stress; using a non-linear gate allows the factor to dampen rather than kill signals, preserving useful cross-sectional information while managing macro risk.
2. **Normalized all raw signal components using cross-sectional ZSCORE prior to weighted summation.** — Hand-tuned weights are ineffective if components have different cross-sectional distributions; standardizing by ZSCORE ensures that each component contributes proportionally to the final signal, regardless of its original raw scale.
3. **Increased the signal smoothing EMA window and refined the decay-weighted trend component.** — High turnover is a primary drag on net fitness; increasing the smoothing window reduces high-frequency churn without sacrificing long-term signal persistence, directly addressing the high turnover regularizer.

