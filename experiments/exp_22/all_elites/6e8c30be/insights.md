# Factor `6e8c30be` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`118ecb48`; explore=`e0af1d09`; inspirations=`4070d689`, `082c4e4c`

## Why this mutation
The mutation improves signal stability by replacing the high-turnover overnight gap with a more persistent VWAP-close divergence and introduces a 60-day EMA for volatility dampening to improve drawdown resistance. These changes address the high signal turnover and poor Martin ratio noted in the lineage insights.

## Insights used
- turnover_regularization
- threshold_tuning
- parameter_tuning

## Concrete changes from the parent
1. **Replaced high-turnover overnight gap signal (open-close gap) with a 5-day smoothed price-to-VWAP divergence.** — Overnight gaps are prone to excessive noise and high transaction costs. Price-to-VWAP divergence captures microstructure mean-reversion more effectively with lower turnover characteristics.
2. **Updated the volatility dampener from a 20-day mean range to a 60-day EMA range.** — A shorter window (20 days) was too reactive to transient spikes, leading to inconsistent position sizing. A 60-day EMA provides a more stable regime-based volatility scaling factor.

