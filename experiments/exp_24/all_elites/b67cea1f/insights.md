# Factor `b67cea1f` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`0d6ac053`; explore=`3e9ffc0c`; inspirations=`bf364aff`, `202d22cd`

## Why this mutation
The parent had excessive turnover (51.5) due to aggressive regime-masking and short-window decays. This mutation stabilizes the churn by increasing decay windows, simplifying the macro mask to prevent Tanh-induced signal flips, and re-normalizing components to additive RANKing to improve signal quality.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (51.5) compared to target (<10). The DECAYLINEAR(120/30) and regime_mask multiplication cause rapid signal flipping. Increase DECAYLINEAR windows to 200/60 for stability.
- [strategy_mutation][beneficial][medium]: Raw alpha construction blends multiple signals with ZSCORE normalization (vol_of_vol). The interaction with RANK() on the final signal likely dilutes the individual component strengths. Test additive RANKing.
- [policy_bias][fragile][medium]: The regime_mask uses Tanh on EMA differences, potentially saturating to +/-1.0 and causing abrupt sign flips in the cross-section. Use a more gradual scaling function or smaller coefficient.

## Concrete changes from the parent
1. **Increased decay windows for signal smoothing and reduced Tanh-coefficient in regime mask.** — Decreasing signal flipping by slowing the adaptive response (DECAYLINEAR(200/60) vs (120/30)) directly addresses the high turnover penalty. Reducing the scaling coefficient in Tanh prevents the regime mask from saturating too early, leading to smoother inter-temporal transitions.
2. **Replaced multiplicative normalization with additive RANK components.** — Multiplicative blending often leads to extreme outliers when components are Z-scored. Standardizing individually through RANKing before combining creates a robust, uniform distribution that prevents single-component dominance in the cross-section.

