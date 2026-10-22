# Factor `dfa08584` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f253083c`; explore=`82c9b3ff`; inspirations=`3f82ccbd`, `f82bf971`

## Why this mutation
The current mechanism suffers from high turnover and poor signal decay. By replacing the short-term 10-bar decay with a 40-bar horizon and introducing an Amihud-style volatility normalization, we stabilize the factor against liquidity noise while improving information persistence, directly addressing the turnover and RankIC issues identified in the lineage.

## Insights used
- turnover_reduction
- liquidity_adaptation
- path_quality

## Concrete changes from the parent
1. **Replaced short-term DECAYLINEAR(10) with a longer-horizon 40-bar decay to reduce turnover.** — High signal turnover (103.1) severely penalized the objective score. Extending the information horizon to 40 bars aligns the signal with the typical persistence of microstructure anomalies, reducing churn and improving the turnover regularizer.
2. **Implemented Amihud-style liquidity normalization: (high - low) / volume.** — Raw price ranges are noisy during low-liquidity events. Normalizing the range by volume provides a more robust estimate of microstructure friction, preventing the alpha from becoming skewed by liquidity-starved price outliers.

