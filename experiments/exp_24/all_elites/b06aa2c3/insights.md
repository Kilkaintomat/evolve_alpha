# Factor `b06aa2c3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2cc9ca8e`; explore=`8c965426`; inspirations=`8f00e908`, `b9d18694`

## Why this mutation
This mutation preserves the successful structure of volatility-normalized microstructure signals while addressing the identified turnover and beta-neutrality weaknesses. By replacing the short 5-day reversal with a 21-day window and adding a residualized beta-neutral component, we expect better information latency and lower strategy turnover.

## Insights used
- turnover_optimization
- signal_integration
- threshold_tuning

## Concrete changes from the parent
1. **Replaced the short 5-day return reversal with a 21-day window and residualized against market returns.** — Extending the reversal window reduces signal noise and improves persistence, while residualization explicitly removes market beta, addressing the poor beta-neutral PnL performance seen in the lineage.
2. **Transitioned from simple ZSCORE to an EWMA-smoothed volatility scaling for the Parkinson range.** — Static rolling volatility (20-day) is prone to regime-change shocks; using an EWMA provides a smoother, more adaptive risk normalization that stabilizes signal rankings during market stress.

