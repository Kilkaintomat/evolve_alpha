# Factor `a0bffaa1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`776b9f9d`; explore=`c04241f9`; inspirations=`1ed12cfa`, `003bceab`

## Why this mutation
The current signal suffers from high turnover and noise-sensitive volatility scaling. By replacing the Parkinson volatility ranking with a smoother non-linear inverse-standard-deviation decay and introducing a trend-consistency filter, we expect to stabilize performance and reduce regularizer costs.

## Insights used
- turnover_optimization
- volatility_scaling
- consistency_improvement

## Concrete changes from the parent
1. **Replaced Parkinson volatility rank scaling with a non-linear inverse-standard-deviation smoother.** — Ranking-based scaling often creates abrupt signal discontinuities. Using a continuous inverse function of volatility (TS_STD) provides a smoother and more robust dampener for tail risk, improving responsiveness.
2. **Added a trend consistency filter using 60-day sign consensus.** — To address poor martin_recency, this filter suppresses signals where recent returns lack direction, ensuring the strategy only trades higher-conviction, persistent trends.
3. **Increased the DECAYLINEAR smoothing window to 90 bars and introduced a liquidity-weighted volume-trend component.** — This reduces the signal turnover dramatically, directly attacking the high turnover regularizer which currently drags down net fitness.

