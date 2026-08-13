# Factor `c00a8766` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`b9d5d384`; explore=`6b9a7402`; inspirations=`44bc2643`, `1446b8e5`

## Why this mutation
The parent factor suffered from high turnover and sensitivity to overnight noise; I have optimized the decay parameters to improve rank stability and replaced the aggressive logistic liquidity filter with a smoother ranking approach to maintain universe coverage. By shifting from the high-churn 'overnight-gap' dependency to a more robust, liquidity-weighted residual momentum, we expect to lower transaction costs and improve the RankICIR.

## Insights used
- High turnover (187.1) penalizes fitness (turnover_reg 0.468). Current factor is too sensitive to intraday noise.
- The Amihud liquidity filter has a steep logistic scale (10x). This may be too aggressive and limit universe coverage.

## Concrete changes from the parent
1. **Standardized the liquidity filter by replacing the aggressive logistic function with a linear RANK transformation.** — Steep logistic gates often binary-filter the universe too aggressively, causing coverage drops; a linear RANK preserves the relative liquidity ordering without the artificial volatility of a threshold transition.
2. **Increased decay window for residual momentum from 120 to 180 bars.** — Slower decay reduces signal churn and prevents the factor from reacting to transient noise, directly targeting the high signal_turnover_ann penalty.

