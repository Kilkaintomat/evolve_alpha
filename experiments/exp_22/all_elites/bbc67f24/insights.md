# Factor `bbc67f24` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8d378185`; explore=`a4be2591`; inspirations=`b835550b`, `d943fb69`

## Why this mutation
I am combining the structural robustness of the price-volume interplay mechanism from Parent 1 with the microstructure-aware liquidity penalty suggested by the insights. This approach introduces a volatility-adjusted momentum signal while using a decay-smoothing mechanism to reduce turnover, directly addressing the identified fitness decay and turnover regularizer penalties.

## Insights used
- turnover_regularization
- alpha_logic
- mechanism_design

## Concrete changes from the parent
1. **Replaced the raw price-volume correlation with a volatility-adjusted momentum interaction using Parkinson range volatility as a risk-dampener.** — High volatility stocks were degrading the Martin ratio; dividing by range volatility ensures the signal prioritizes stable trends over noisy price moves.
2. **Increased the smoothing lookback (DECAYLINEAR) from 5 to 15 bars.** — This directly reduces the turnover regularizer penalty, which was identified as a major bottleneck for fitness by significantly lowering annual signal turnover.

