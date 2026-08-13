# Factor `d18cb487` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f5bb2227`; explore=`658445df`; inspirations=`36fa4cd4`, `545eb70b`

## Why this mutation
I combined the liquidity-risk assessment framework of the parent with a more robust, volatility-normalized regime dampener to address the high-turnover / low-icir instability. By replacing the brittle binary regime mask with a volatility-aware sigmoid and incorporating an Amihud-rank liquidity filter, we aim to stabilize signal turnover while maintaining alpha quality.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [parameter_tuning]

## Concrete changes from the parent
1. **Replaced the binary market momentum dampener with a volatility-adjusted sigmoid transition function (tanh of Z-scored momentum).** — Binary thresholding creates 'cliff' effects in trading decisions during market transitions. A continuous sigmoid ensures smoother signal participation, reducing unnecessary turnover and preventing signal artifacts during regime shifts.
2. **Applied rank-based normalization to the Amihud liquidity factor before interaction with spread metrics.** — Raw Amihud illiquidity is highly sensitive to outliers. Rank-transforming it ensures that liquidity penalties act relative to the cross-section, preventing extreme illiquid days from distorting the entire liquidity-risk ranking.
3. **Increased the volatility dampener window (vol_of_vol) from 20 to 60 days.** — A 20-day window is too sensitive to transient noise, causing the signal to churn unnecessarily. A 60-day window captures structural volatility regimes, which improves signal stability and reduces rank-autocorrelation.

