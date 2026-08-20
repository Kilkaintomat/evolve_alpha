# Factor `35e3a11e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0a3de27e`; explore=`2fdda6d7`; inspirations=`e79945e3`, `7bfd1dd3`

## Why this mutation
The existing strategy (a 30-bar price slope) is highly correlated with established momentum styles and suffers from excessive turnover and noise. I am replacing this with a multi-factor microstructure approach that combines intraday pressure, liquidity shocks, and trend consistency to capture idiosyncratic alpha, while using a longer EMA for smoothing to improve the Martin Ratio and reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_diversification][beneficial][high]
- [turnover_optimization][harmful][high]

## Concrete changes from the parent
1. **Integration of multi-component microstructure signal combining intraday pressure (normalized by volatility), overnight gaps, and Amihud liquidity shocks.** — Moving beyond price-only trends to microstructure-sensitive features captures idiosyncratic alpha that is less crowded and more robust to market regimes.
2. **Applied dynamic volatility scaling using Parkinson-based range estimates and increased the smoothing duration (EMA 30 to 60) to reduce signal churn.** — Scaling by volatility suppresses noisy signals in high-uncertainty regimes, while longer smoothing reduces turnover regularizer penalties, directly addressing the fitness concerns identified in recent generations.

