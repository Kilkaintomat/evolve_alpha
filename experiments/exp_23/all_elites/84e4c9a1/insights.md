# Factor `84e4c9a1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7fa1676c`; explore=`8245d43b`; inspirations=`8d1469c7`, `a53577e8`

## Why this mutation
I am combining the residual momentum framework with a new microstructure-based liquidity filter (Amihud relative to volume) to improve signal quality and style diversity. By increasing the smoothing window and adding a return-intensity dampener, I aim to stabilize the signal and reduce the high turnover that currently penalizes the fitness score.

## Insights used
- style_diversification
- turnover_reduction
- volatility_adjustment

## Concrete changes from the parent
1. **Integrated an Amihud-style illiquidity proxy (abs(ret)/value) normalized by its 60-day median.** — Adding this liquidity-adjusted metric helps filter out noise in illiquid stocks, which is especially important for improving the signal-to-noise ratio in the residual momentum framework.
2. **Increased DECAYLINEAR smoothing window from 60 to 90 bars and introduced a volatility-dampened residual momentum.** — Expanding the decay window directly addresses the turnover_reg penalty observed in lineage, which was identified as a key bottleneck for fitness improvement.

