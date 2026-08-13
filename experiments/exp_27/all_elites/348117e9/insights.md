# Factor `348117e9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`edb9f7ce`; explore=`d199cb3a`; inspirations=`0a3de27e`, `27cc4bce`

## Why this mutation
I created a macro-conditioned idiosyncratic momentum factor that combines overnight gap behavior with beta-residualization to isolate persistent alpha. By replacing brittle thresholds with continuous Z-scoring and applying decay-based smoothing, I address the high-turnover and decay-horizon bottlenecks identified in the parents.

## Insights used
- mechanism_design
- turnover_reduction
- policy_bias

## Concrete changes from the parent
1. **Implemented a beta-residual idiosyncratic return component with decay-based smoothing to replace raw price-level signals.** — Residualizing returns via REGBETA removes market exposure, while DECAYLINEAR stabilizes the signal, reducing turnover and increasing the information horizon.
2. **Incorporated overnight gap behavior (open vs previous close) into the idiosyncratic momentum calculation.** — Overnight information diffusion is a distinct alpha source; incorporating this allows the model to capture microstructure frictions that are less explored.

