# Factor `d8366c9b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6d024b73`; explore=`b4a4e35f`; inspirations=`ce84ef55`, `edcfa87a`

## Why this mutation
I am combining the liquidity-aware microstructure intensity from the successful Parent 2 with a smoothing decay mechanism to address the high turnover identified in the lineage. By replacing raw volume and volatility windows with smoothed, longer-term variants, I expect to preserve the alpha's distinct mechanism while significantly reducing portfolio churn.

## Insights used
- [turnover_optimization] beneficial high
- [strategy_mutation] beneficial medium
- [robustness_check] beneficial medium

## Concrete changes from the parent
1. **Introduced a DECAYLINEAR smoothing component to the factor output to reduce high-frequency noise and portfolio churn.** — High annual signal turnover penalizes the overall fitness score. Smoothing the signal with DECAYLINEAR preserves the long-term directional alpha while stabilizing the cross-sectional ranking.
2. **Expanded the volatility normalization window from 20 to 128 days to create a more regime-consistent denominator.** — Short-term volatility spikes induce noise into the denominator, causing unstable factor values. A longer lookback provides a more stable baseline for volatility, improving the consistency of the risk-adjusted intensity metric.

