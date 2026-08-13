# Factor `609673b6` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2690b698`; explore=`fa66ff83`; inspirations=`48bf0958`, `3abe0cd2`

## Why this mutation
I am synthesizing the high-fitness trend/momentum logic of the top parent with the volatility-adjusted mechanism inspired by the exploration-heavy parent. By replacing static volatility weights with a dynamic ZSCORE-based volatility-adjusted trend and introducing a liquidity-aware Amihud-based filter, I expect to reduce signal turnover and improve the risk-adjusted return.

## Insights used
- turnover_tuning
- strategy_mutation
- mechanism_exploration

## Concrete changes from the parent
1. **Replaced static volatility scaling with a dynamic 60-day volatility-adjusted momentum signal.** — Volatility-adjusting the momentum (ret / TS_STD) scales the signal by risk, preventing high-volatility assets from dominating the ranking when they are not generating consistent risk-adjusted returns, thus improving Sharpe.
2. **Introduced an Amihud liquidity penalty, calculated as 1/(1+RANK(TS_MEAN(abs(ret)/value, 60))).** — This liquidity filter penalizes assets with high microstructure friction. Reducing exposure to illiquid assets lowers the turnover regularizer penalty and improves execution efficiency.
3. **Unified intraday signals into an 'intraday-pressure' component.** — Combining the overnight gap and close/vwap reversion reduces signal dimensionality and noise, simplifying the synthesis weights.

