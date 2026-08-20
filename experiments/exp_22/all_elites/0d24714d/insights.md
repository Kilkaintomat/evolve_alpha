# Factor `0d24714d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`09e4f087`; explore=`a39b3294`; inspirations=`eaff599d`, `47908c30`

## Why this mutation
This mutation targets the high signal turnover and poor Martin ratio of the parent strategy by introducing a regime-aware weighting for the liquidity signal and tightening signal persistence. By replacing raw volatility with a Parkinson-range-adjusted volume-price divergence, we capture microstructure frictions more robustly while better managing drawdown risk.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_innovation

## Concrete changes from the parent
1. **Implemented a regime-aware liquidity filter by normalizing Amihud illiquidity with a rolling median and weighting by the sign of past macro trends (USDRUB).** — Normalizing by median illiquidity improves stability across regimes, and the USDRUB trend sign conditions the factor to macro-led market movements, reducing Drawdown during periods of stress.
2. **Replaced the simple 20-day DECAYLINEAR with a 10-day EMA and added a Parkinson-range volatility dampener.** — Shortening the decay window improves responsiveness to alpha decay, while the volatility dampener explicitly penalizes names with high intraday range, directly addressing the negative Martin ratio.

