# Factor `1ff34a7a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`598c0f6a`; explore=`c13a4268`; inspirations=`99d3fc93`, `988014af`

## Why this mutation
The signal was improved by integrating overnight/intraday information to capture neglected microstructure and by refining the decay window to address excessive turnover. Parkinson volatility scaling and abnormal volume normalization were preserved and enhanced to ensure a more robust idiosyncratic alpha signal.

## Insights used
- mechanism_expansion
- turnover_optimization
- liquidity_normalization

## Concrete changes from the parent
1. **Integrated an overnight gap component and cross-sectional rank of abnormal volume.** — Adding overnight gap information diversifies the signal mechanism beyond volume-flow analysis, while ranking abnormal volume helps stabilize the signal against extreme liquidity outliers.
2. **Increased the DECAYLINEAR window from 45 to 90 bars.** — Lengthening the decay horizon stabilizes the ranking and significantly reduces the turnover regularizer penalty, which is critical for achieving better fitness in the current regime.

