# Factor `7fd95992` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ec6ba8e`; explore=`8899a0df`; inspirations=`ee1e5806`, `67b81d7c`

## Why this mutation
I am addressing the high turnover and liquidity-sensitivity issue by reducing the smoothing window and replacing the rigid drawdown filter with a more robust liquidity-based mechanism. This should stabilize the signal and improve the RankIC decay, directly tackling the fitness degradation observed in the parent.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Reduced smoothing window from 504 days to a 40/120-day blend and introduced EMA smoothing for the regime mask.** — High turnover (46.8) was punishing fitness; shorter, multi-scale decay captures regime changes faster while EMA-smoothing the regime mask prevents rapid signal flipping during noise.
2. **Replaced the rigid drawdown dampenener with a price-volatility-normalized trend persistence (RSQUARE_T/Parkinson).** — The drawdown-based filter was punishing healthy volatility; a persistent-trend-to-volatility ratio better identifies structural alpha while maintaining consistent performance across market regimes.

