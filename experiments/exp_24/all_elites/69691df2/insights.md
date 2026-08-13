# Factor `69691df2` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`26ee9d52`; explore=`58c8dbeb`; inspirations=`619733cd`, `60db873a`

## Why this mutation
I am combining the microstructure pressure (C-VWAP) with an explicit volatility-scaling mechanism and faster turnover decay to address the high-turnover/high-drawdown issues noted in parent metrics. This hybrid approach preserves the proven microstructure signal while introducing targeted components (Parkinson range, faster decay) to improve risk-adjusted returns and signal agility.

## Insights used
- turnover_optimization
- volatility_scaling
- mechanism_expansion

## Concrete changes from the parent
1. **Improved volatility scaling using Parkinson range (High-Low) instead of simple price standard deviation; specifically used 20-day smoothed Parkinson volatility to dampen signal during regimes of high intraday uncertainty.** — Parkinson volatility is more efficient than standard deviation for intraday price action and effectively reduces signal strength during volatile regimes, directly addressing the poor Martin ratio and drawdown issues.
2. **Reduced smoothing window of DECAYLINEAR from 60 to 20; applied a faster-decaying signal logic to improve responsiveness to microstructure shifts.** — The previous 60-day window was too sluggish, causing high autocorrelation and inability to capture short-term alpha; shortening it improves ICIR by reacting faster to price shocks.
3. **Added an overnight gap component: (Open - Prev_Close) / Prev_Close with a negative sign to capture mean reversion of institutional overnight gaps.** — Overnight gaps provide a non-correlated signal source compared to intraday C-VWAP pressure, improving the diversification of the signal and potentially increasing RankIC.

