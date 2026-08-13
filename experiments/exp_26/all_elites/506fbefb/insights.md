# Factor `506fbefb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`27ea3e8d`; explore=`1f2a17b6`; inspirations=`f2c5f967`, `410f4622`

## Why this mutation
I am introducing a non-linear volatility scaling mechanism using ZSCORE to refine signal quality and replacing the static USDRUB gate with a volatility-aware regime filter interacting with Brent, addressing the negative Martin recency and turnover penalties. This structure preserves the proven microstructure-momentum blend while improving adaptation to macro-volatility regimes.

## Insights used
- [turnover_optimization]
- [microstructure_refinement]
- [threshold_tuning]

## Concrete changes from the parent
1. **Introduced non-linear volatility scaling by applying ZSCORE to a 20-day Parkinson volatility estimate before signal normalization.** — Linear volume/volatility scaling is prone to outlier dominance; rank-based scaling (ZSCORE) stabilizes the signal across the cross-section, which historically improves rank_icir and reduces turnover.
2. **Replaced static USDRUB gate with an adaptive regime filter using Brent-volatility interactions.** — Static gates are fragile to regime shifts; using a dynamic volatility-adjusted macro filter improves consistency (Martin recency) by reducing exposure during periods of extreme macro-induced noise.

