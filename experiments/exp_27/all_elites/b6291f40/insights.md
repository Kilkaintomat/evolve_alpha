# Factor `b6291f40` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`309389b7`; explore=`61076f89`; inspirations=`6f4c00a1`, `66b3c91b`

## Why this mutation
The signal was improved by addressing the high turnover and decay issues identified in the lineage. By replacing the noisy ZSCORE-based daily combination with a DECAYLINEAR-weighted moving average of abnormal volume and price-VWAP pressure, we create a more persistent signal that is less prone to idiosyncratic spikes and turnover penalties.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Integration of volume-weighted microstructure pressure using a DECAYLINEAR smoothing mechanism.** — Replacing raw daily cross-sectional combinations with a DECAYLINEAR smoothing window directly addresses the signal decay and high turnover issues. This creates a state-persistent signal that is more resilient to microstructure noise.
2. **Application of volume-flow anomaly normalization using abnormal turnover ratios.** — Scaling the signal by turnover relative to its long-term average filters out liquidity-constrained periods, focusing capital allocation on high-conviction events where the alpha signal is more reliable.

