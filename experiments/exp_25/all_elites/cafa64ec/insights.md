# Factor `cafa64ec` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f03adbcc`; explore=`41f17b6f`; inspirations=`9e5145f3`, `8253c0c7`

## Why this mutation
I am replacing the high-churn, style-crowded residual momentum signal with a microstructure-based price-volume interplay mechanism. By integrating VWAP divergence, overnight gaps, and Amihud liquidity weighting, I move away from trend-following and toward execution-friction anomalies that are inherently less correlated with standard momentum.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][beneficial][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Replaced RESI_T(close, 60) with a multi-factor microstructure signal comprising price-to-VWAP divergence, overnight gaps, and an Amihud-based liquidity filter.** — The original trend-following logic was style-crowded and prone to high turnover. By shifting to microstructure-based factors, we capture anomalies related to execution frictions and liquidity-driven price pressure, which are theoretically more robust and less correlated with standard momentum.
2. **Implemented an Amihud illiquidity weighting and DECAYLINEAR smoothing to explicitly manage turnover and execution costs.** — High turnover was a primary fitness constraint. Liquidity-based weighting penalizes illiquid or high-noise names, while DECAYLINEAR smoothing improves information decay horizons and reduces rapid signal flipping.

