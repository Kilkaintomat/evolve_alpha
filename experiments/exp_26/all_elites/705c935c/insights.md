# Factor `705c935c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`38bba9a5`; explore=`0e003fd8`; inspirations=`d95b3c89`, `6e66773e`

## Why this mutation
I am introducing a multi-scale microstructure signal that blends rapid intraday mean-reversion with a liquidity-aware overnight gap mechanism. By moving from long-horizon (40d) smoothing to shorter-term, volatility-scaled components, I expect to capture faster information decay while reducing signal churn and improving the RankICIR profile.

## Insights used
- strategy_mutation]beneficial]high
- threshold_tuning]beneficial]medium
- strategy_mutation]beneficial]medium

## Concrete changes from the parent
1. **Replaced static 40-day EMA components with a 15-day adaptive EWMA structure to better capture rapid microstructure shifts.** — Long-horizon signals were too slow for modern turnover constraints; this transition prioritizes recent information while maintaining enough persistence to be rank-stable.
2. **Integrated an Amihud-style liquidity proxy (absolute return normalized by ruble turnover) as a direct multiplicative penalty on the signal.** — Replacing a simple turnover rank with an asset-specific liquidity cost proxy helps the model avoid trading in illiquid names that cause execution slippage.
3. **Implemented volatility scaling using the Parkinson range (high/low) normalized by a 20-day trailing window.** — Security-specific volatility scaling is more robust than market-wide regimes, as it dynamically scales position sizing according to the tail risk of each individual asset.

