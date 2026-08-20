# Factor `5ee490db` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3ee71a4b`; explore=`8686e5da`; inspirations=`81ec65e2`, `5435b286`

## Why this mutation
I am combining the structural robustness of the microstructure gap/drift decomposition with a refined, faster-reacting signal mechanism. By reducing the smoothing window and replacing additive Z-scores with non-linear interactions, this design aims to capture alpha while maintaining turnover within acceptable bounds.

## Insights used
- [turnover_optimization][harmful][high]
- [microstructure_mechanism][fragile][medium]
- [alpha_interaction][fragile][medium]

## Concrete changes from the parent
1. **Replaced additive Z-score components with a multiplicative interaction model.** — Additive models lose the non-linear relationship between intraday drift and gap components; moving to a product-based interaction preserves the joint information necessary for alpha.
2. **Reduced the EMA smoothing window from 40 to 15 bars.** — A 40-bar smoothing window was too slow for the beta-neutral execution lag; 15 bars provides a better balance between turnover reduction and signal decay.

