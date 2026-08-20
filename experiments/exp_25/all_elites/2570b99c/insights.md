# Factor `2570b99c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`011484b2`; explore=`eaa1a380`; inspirations=`174630f9`, `7d5947c2`

## Why this mutation
I am combining the microstructure-based Parkinson volatility scaling from the secondary parent with the liquidity-filtering approach of the primary parent. By introducing an overnight gap component and shortening the EMA window, I aim to create a more responsive, style-neutral alpha factor that better captures intraday microstructure frictions.

## Insights used
- strategy_mutation [beneficial] [high]: Introduce intraday gap (open/close) or overnight-to-intraday decomposition.
- strategy_mutation [harmful] [medium]: Subtracting RANK(log_turnover) introduces liquidity bias.
- parameter_tuning [rigid] [high]: Factor autocorrelation is 0.997... Reduce EMA window to 5-10 to increase alpha capture.

## Concrete changes from the parent
1. **Incorporated overnight gap (open/prev_close) as an alpha signal component.** — Overnight gaps are a source of microstructure friction and price discovery that are distinct from standard momentum; adding this component provides a unique mechanism for alpha unrelated to daily-bar price trends.
2. **Replaced the rigid EMA(20) smoothing with a faster EMA(8) and removed the liquidity rank subtraction.** — Shortening the window improves responsiveness (alpha capture), while removing the turnover rank subtraction eliminates the documented liquidity bias that was crowding out independent alpha signals.

