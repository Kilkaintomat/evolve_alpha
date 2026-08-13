# Factor `f7fa82e9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`791e5f0d`; explore=`d1731c40`; inspirations=`aed4bbf9`, `bc3d1b37`

## Why this mutation
Used Parent 2's structure but replaced the overly static 120-day decay with a 42-day window to boost responsiveness. Integrated Amihud liquidity with an added turnover-ratio penalty as suggested by insights to sharpen the idiosyncratic signal and lower style correlation.

## Insights used
- strategy_mutation
- parameter_tuning
- policy_bias_optimization

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 120 to 42 bars to improve signal responsiveness and better capture recent idiosyncratic performance.** — High lag (120 bars) in the parent caused signal stagnation. Shortening this increases the RankICIR by allowing the factor to adapt faster to new regime shifts.
2. **Integrated a turnover ratio into the Amihud liquidity denominator to create a dual-friction penalty (IdioRet / (Value * Turnover)).** — This further penalizes stocks with high price impact per unit of volume, strengthening the liquidity-based anomaly and differentiating the mechanism from simple momentum.
3. **Replaced the constant (0.1) in the Parkinson volatility dampener with an adaptive TS_STD(ret, 21) based scaling factor.** — Static constants fail when market volatility regimes shift. Dynamic scaling ensures the dampen factor remains robust across different volatility environments.

