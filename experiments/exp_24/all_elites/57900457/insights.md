# Factor `57900457` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`6bef8f6e`; explore=`e2237077`; inspirations=`8ac842dd`, `eea0f745`

## Why this mutation
The current signal suffers from high turnover and sensitivity to microstructure noise. By shifting to a longer-horizon DECAYLINEAR smoothing and introducing an Amihud liquidity penalty, I aim to suppress noise while maintaining the core trend-consistency signal, thereby improving the recency-weighted RankICIR by reducing execution drag.

## Insights used
- Turnover (48.3) is too high, leading to a 0.121 penalty. Increase the EMA smoothing window beyond 126 or apply a stronger rank-autocorrelation penalty to reduce churn and improve net fitness.
- Replace the simple EMA with a DECAYLINEAR smoothing mechanism on the final signal to prioritize more recent information while maintaining a lower turnover profile.

## Concrete changes from the parent
1. **Replaced EMA with DECAYLINEAR (360-day window) for signal smoothing.** — Moving to a linear decay structure forces the signal to prioritize more recent data points while tempering the volatility of the output, directly addressing the high turnover and autocorrelation issues.
2. **Corrected Amihud liquidity filter logic to positively penalize illiquidity.** — The previous implementation incorrectly scaled the liquidity filter (using an inverse rank). By re-aligning so higher Amihud ratios (more illiquid) result in lower signal weights, the factor avoids noise-heavy, illiquid names that currently drag on net PnL.

