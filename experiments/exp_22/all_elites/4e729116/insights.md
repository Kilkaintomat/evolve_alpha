# Factor `4e729116` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`573d82a3`; explore=`200b6ff5`; inspirations=`487ad80f`, `bb63e9c3`

## Why this mutation
I am introducing an intraday-overnight volatility decomposition to replace current rigid microstructure signals, and incorporating a lead-lag macro correlation with USDRUB to diversify away from saturated momentum styles. This strategy preserves the stable trend mechanism while improving regime-adaptability and reducing style clone risk.

## Insights used
- strategy_mutation [harmful] [high]
- policy_bias_optimization [beneficial] [high]
- mechanism_expansion [beneficial] [high]
- strategy_mutation [beneficial] [medium]

## Concrete changes from the parent
1. **Implemented intraday-overnight decomposition using open/close price ratios.** — Decoupling price action into overnight gaps and intraday drifts captures information diffusion patterns that are independent of standard trailing momentum, mitigating style crowding and enhancing alpha signal quality.
2. **Integrated USDRUB lead-lag macro correlation as a regime-tilting factor.** — By tilting momentum signals based on the cross-correlation with USDRUB trends, the strategy adapts to macro-driven regime shifts, reducing reliance on pure equity factors and improving cross-regime consistency.
3. **Increased EMA smoothing windows to 500 days for core trend and liquidity components.** — Lengthening the lookback period for alpha signal components significantly reduces the churn of the long-only book, lowering annual signal turnover and mitigating the regularizer penalty on fitness.

