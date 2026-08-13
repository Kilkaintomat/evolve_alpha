# Factor `c52dd92b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d95b3c89`; explore=`6e66773e`; inspirations=`5cf624b2`, `0e3e9157`

## Why this mutation
I am introducing a combination of an overnight gap component and a longer-term liquidity filter to diversify away from pure microstructure drift. I am also increasing the smoothing window to combat the high turnover seen in the parent, improving the efficiency of the beta-neutral book.

## Insights used
- strategy_mutation
- turnover_optimization
- structural_bias

## Concrete changes from the parent
1. **Integration of an overnight gap return component (open/close_prev) to capture non-overlapping microstructure information.** — Adding an overnight return component differentiates the signal from pure intraday momentum, potentially lowering style correlation and providing a fresh source of alpha.
2. **Increased DECAYLINEAR smoothing window to 180 bars and replaced 60-day beta with 252-day.** — These changes slow down the signal evolution (reducing turnover) and stabilize the beta neutralization, both of which are critical for increasing the net fitness and robustness of the beta-neutral book.

