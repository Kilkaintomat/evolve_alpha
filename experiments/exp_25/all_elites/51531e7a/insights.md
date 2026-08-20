# Factor `51531e7a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`435ad55b`; explore=`b5042fbc`; inspirations=`92876d1c`, `6d2b8235`

## Why this mutation
This mutation preserves the structural liquidity-risk mechanism while replacing the noisy, high-turnover abnormal volume component with a more stable, decay-weighted trend signal. By using ZSCORE-normalization on components before aggregation, we reduce the volatility bias that previously crowded the signal into liquidity-style clones.

## Insights used
- [turnover_optimization][harmful][high]
- [volatility_scaling][fragile][medium]
- [matrix_reinitialization][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the volatile volume-based signal with a decay-weighted trend component, specifically using DECAYLINEAR(EMA(c, 20), 60) for trend persistence.** — High turnover was driven by noisy volume-based signals; incorporating decay-weighted trend persistence stabilizes the signal and reduces daily churn while maintaining structural information.
2. **Implemented ZSCORE preprocessing for all intermediate signal components (liquidity proxy and volatility) before normalization.** — Standardizing components via ZSCORE prevents dominant-feature scaling issues (liquidity vs volatility) and ensures that the composite factor is not biased by the raw magnitude of a single component.

