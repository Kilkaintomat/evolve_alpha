# Factor `8b3dc890` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c710e37a`; explore=`d32b8de0`; inspirations=`43c3d133`, `49bf367d`

## Why this mutation
I am introducing a macro-conditioned signal based on Brent oil price trends to diversify the style profile and reducing the turnover via extended decay windows. These changes address the high signal turnover and style correlation identified in the parent program metrics.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Introduced a Brent-oil trend interaction into the momentum component.** — Adding a commodity-trend filter helps capture macro-regime shifts, reducing reliance on simple residual momentum and lowering the style correlation with pure momentum clones.
2. **Expanded DECAYLINEAR windows from 120 to 250 bars.** — Increasing the decay window makes the signal more persistent and less sensitive to daily noise, which directly addresses the high signal_turnover_ann and improves the RankICIR.
3. **Replaced the 60-day median relative volume with a 252-day median.** — A longer window for the volume filter increases signal stability and reduces rank autocorrelation, keeping it further from the saturation threshold.

