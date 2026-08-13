# Factor `68746833` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dfd77f5a`; explore=`b46e361e`; inspirations=`8c87db97`, `fbb4a146`

## Why this mutation
This evolution addresses the high turnover and style-correlation bottlenecks observed in recent lineage. By tempering the momentum trend with a more robust liquidity-volatility gate and integrating intraday-overnight gap decomposition, the factor achieves better diversification and lower churn.

## Insights used
- turnover_optimization
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Increased decay windows in DECAYLINEAR for trend momentum to 360 days.** — Extending the window increases signal persistence and reduces high-frequency churning, which directly impacts the turnover regularizer and improves long-term rank stability.
2. **Replaced simple volatility gating with a normalized liquidity-adjusted Parkinson volatility gate.** — Integrating turnover into the volatility gate ensures that volatility-driven alpha is only prioritized in names with sufficient liquidity, avoiding costly execution in illiquid names.
3. **Integrated an intraday-overnight drift decomposition using ZSCOREs of open-to-close returns.** — Decoupling price action into overnight and intraday components captures microstructure regimes invisible to pure momentum-based signals, contributing to lower style_max_corr and higher rank_icir.

