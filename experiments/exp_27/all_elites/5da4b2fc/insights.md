# Factor `5da4b2fc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`81ec65e2`; explore=`b31f4a38`; inspirations=`2688ab59`, `761389d7`

## Why this mutation
The existing factor suffers from high turnover and poor drawdown management. By introducing a volatility-normalized VWAP deviation and a longer-term trend alignment, we reduce sensitivity to market microstructure noise while maintaining the core flow-price divergence mechanism.

## Insights used
- strategy_mutation
- turnover_optimization
- feature_engineering

## Concrete changes from the parent
1. **Incorporated volatility-adjusted VWAP pressure using a 60-bar Parkinson range normalization.** — Normalizing by range-based volatility helps address the poor drawdown management (low Martin ratio) by scaling down signal impact in high-volatility regimes where microstructure noise dominates.
2. **Extended signal smoothing window from 20 to 60 bars.** — Increasing the smoothing window reduces high signal turnover, which lowers the regularizer penalty and improves the stability of the beta-neutral book ranking.

