# Factor `b74ae34d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`22a15158`; explore=`d2e8b687`; inspirations=`791e5f0d`, `61e7879c`

## Why this mutation
Acting on high turnover and poor signal consistency, I increased the DECAYLINEAR smoothing window to 252 days to stabilize the ranking. I replaced the redundant volatility scaling with a tail-risk penalty using TS_SKEW to improve the poor martin_recency, and incorporated a liquidity-beta adjustment to the gap component for better microstructure friction capture.

## Insights used
- High turnover (50.3) is significantly penalizing fitness (0.126 regularizer). Current DECAYLINEAR smoothing (60/120) is insufficient to stabilize the signal. Increase smoothing to 252 days to improve rank_autocorr.
- The 'gap' (overnight) component is underutilized (15% weight). Incorporate liquidity-beta to market-wide Amihud shocks to better capture intraday microstructure frictions.
- The signal strategy experiences inconsistent drawdown blocks; implement a tail-risk penalty factor based on TS_SKEW of returns.

## Concrete changes from the parent
1. **Increased signal smoothing window to 252 days.** — Extending the smoothing window reduces annual turnover and improves rank autocorrelation, addressing the excessive fitness penalty from turnover regularization.
2. **Integrated TS_SKEW as a tail-risk penalty factor.** — Applying a penalty based on returns skewness helps filter out assets prone to extreme negative outliers, improving the consistency of performance across drawdown blocks.
3. **Enhanced gap component with liquidity-beta sensitivity to market Amihud shocks.** — Integrating microstructure frictions better captures the information diffusion process during intraday periods, augmenting the alpha signal's robustness.

