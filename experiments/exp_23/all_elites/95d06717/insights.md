# Factor `95d06717` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8890559a`; explore=`49bf367d`; inspirations=`d32b8de0`, `f90fb3e0`

## Why this mutation
The factor suffers from high turnover and noise. I am introducing a mean-reverting component based on overnight gaps to stabilize alpha and replacing the rigid clipping with tanh squashing to better preserve tail rankings while reducing sensitivity to extreme price moves.

## Insights used
- strategy_mutation[beneficial][high]
- threshold_tuning[fragile][medium]
- strategy_mutation[harmful][high]

## Concrete changes from the parent
1. **Integration of an overnight gap mean-reversion component.** — Added opening-to-previous-close gap signal to counteract excessive momentum and stabilize alpha during volatility spikes, addressing poor Martin recency.
2. **Replaced hard clipping with a tanh-based non-linear squashing function.** — Hard clipping at [-3, 3] is rigid and discards extreme relative information. Tanh allows for continuous, smooth ranking of outliers that preserves signal directionality while curbing extreme influence.
3. **Extended decay windows to 252 bars for momentum components.** — Increasing the decay window significantly smooths the signal, reducing the high signal turnover (159.6) and lowering costs, directly addressing the fitness penalty.

