# Factor `25e6b831` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3f6bbff0`; explore=`41c1405e`; inspirations=`342dcb53`, `5f69cdb7`

## Why this mutation
I am replacing the simplistic volume-directional signal with a multi-factor microstructure approach that combines liquidity-adjusted momentum and macro-conditioned volatility. This transition explicitly targets the low ICIR and negative Martin ratio of the parent while introducing a novel mechanism to reduce style correlation with momentum clones.

## Insights used
- [mechanism_mutation][beneficial][high]
- [mechanism_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Synthesized a macro-conditioned Amihud liquidity factor; replaced volume flow with liquidity-risk premium and USDRUB-trend interactions.** — Moving away from simple volume-based signals helps reduce the high style correlation with existing momentum factors. Interacting the signal with USDRUB trends allows it to capture macro-regime sensitivity, which stabilizes performance across diverse market phases.
2. **Implemented volatility-adjusted residual returns using a rolling OLS framework; replaced raw price direction with standardized idiosyncratic alpha.** — Volatility-adjusted returns provide a more robust measure of performance than raw returns. Standardizing by idiosyncratic risk effectively normalizes cross-sectional comparison, directly improving the informativeness of the factor ranking.

