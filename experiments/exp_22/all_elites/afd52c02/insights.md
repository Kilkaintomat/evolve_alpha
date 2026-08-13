# Factor `afd52c02` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`b97ea609`; explore=`4823b4ba`; inspirations=`407b1085`, `2d829e38`

## Why this mutation
Increased signal responsiveness by reducing the EMA smoothing window and refined the lottery-effect penalty to improve tail-risk management and regime-consistency. These changes directly address the high autocorrelation and poor recency performance observed in the parent lineage.

## Insights used
- [strategy_mutation][beneficial][high]: Factor autocorrelation is 0.975 (too high/slow). The EMA(raw_signal, 8) smoothing is too aggressive, suppressing signal agility. Reduce smoothing window to improve responsiveness and lower turnover penalty.
- [policy_bias_optimization][beneficial][medium]: Lottery penalty (TS_MAX(daily_ret, 5)) is currently weighted with -0.3. Increasing this negative weight can further penalize high-vol junk, effectively filtering stocks prone to underperformance.
- [strategy_mutation][beneficial][high]: The Martin ratio is low (-3.578). This indicates poor performance in recent half-year blocks. Introduce a decay-weighted performance component to prioritize regime-consistent signals over historically consistent ones.

## Concrete changes from the parent
1. **Increased the penalty weight for high-volatility lottery stocks and reduced the final signal smoothing window to improve responsiveness.** — High-volatility lottery stocks often exhibit mean-reversion or persistent underperformance; increasing the negative weight on these assets improves the signal's information content. Simultaneously, reducing the smoothing window lowers factor autocorrelation, allowing the strategy to adapt faster to sudden regime shifts.
2. **Integrated a simple trend-persistence penalty to prioritize regime-consistent performance.** — By incorporating a performance-based weight, the model favors signals that have demonstrated consistency in recent history, helping mitigate the poor recency-weighted Martin ratio identified in the lineage metrics.

