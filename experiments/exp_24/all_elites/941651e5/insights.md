# Factor `941651e5` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`36fa4cd4`; explore=`e921859b`; inspirations=`f5bb2227`, `2027f066`

## Why this mutation
The current factor suffers from excessive turnover, as evidenced by the high signal_turnover_ann and negative b2_sharpe. I am refining the signal by transitioning from a rigid EMAsmoothing to a DecayLinear decay and incorporating a more robust liquidity filter derived from the Amihud mechanism.

## Insights used
- [turnover_optimization]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced rigid static EMA(360) smoothing with a more responsive DecayLinear weighting to improve signal persistence while reducing churn.** — EMAs are prone to 'lagging' the signal too much in fast-moving regimes; DecayLinear provides a more structured decay of past information which helps stabilize the factor ranking over time.
2. **Introduced a cross-sectional rank-based filter on the Amihud illiquidity proxy to prioritize high-liquidity assets.** — Raw Amihud values are extremely sensitive to outliers, causing spike-induced turnover; ranking the liquidity proxy ensures consistent participation in liquid names.

