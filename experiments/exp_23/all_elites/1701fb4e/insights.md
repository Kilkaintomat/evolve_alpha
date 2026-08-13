# Factor `1701fb4e` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`58ed755b`; explore=`044c21d7`; inspirations=`7db9a610`, `88f744ca`

## Why this mutation
This evolution refines the parent's mechanism by replacing the binary persistence filter with a smooth, decay-based ranking to address high turnover. It also integrates a macro-conditioning signal (USDRUB correlation) to improve the factor's stability in varied regimes, directly addressing the poor Martin ratio and style correlation metrics.

## Insights used
- turnover_reduction
- new_mechanism
- persistence_logic

## Concrete changes from the parent
1. **Replaced binary persistence masking with a decay-weighted signal accumulation.** — Binary filters induce discontinuous rank shifts that increase signal turnover. A decay-weighted accumulation provides a continuous, smoother transition that helps lower gross turnover and reduces the regularized fitness penalty.
2. **Introduced USDRUB-residual interaction as a macro-conditioning mechanism.** — Adding macro-conditioning improves the model's adaptability to regime shifts, helping the factor maintain consistency (improving the martin_recency) while lowering style correlation with standard momentum factors.

