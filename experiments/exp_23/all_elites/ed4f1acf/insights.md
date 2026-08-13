# Factor `ed4f1acf` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`342dcb53`; explore=`3f6bbff0`; inspirations=`74d25d46`, `781a1748`

## Why this mutation
To address high signal turnover (150.8) and negative Martin recency, I introduced a smoothing constraint using a longer decay window for the core signal and replaced the linear drawdown penalty with a smoother, non-linear exponential decay. This prioritizes structural trend persistence over transient noise, directly tackling the high turnover and improving the consistency of performance across sub-windows.

## Insights used
- High signal turnover (150.8) penalizes fitness. Increase decay windows or add a smoothness constraint (e.g., TS_MEAN on factor) to reduce rank churn and lower turnover_reg.
- The negative Martin ratio (-3.601) suggests the current drawdown penalty (dd_penalty) is ineffective. Replace the linear dd_penalty with a non-linear decay of the distance to peak.

## Concrete changes from the parent
1. **Increased signal smoothing by extending the DECAYLINEAR window from 120 to 180 bars for the residual momentum component.** — Extending the window reduces rank churn and signal noise, which directly lowers the turnover regularizer penalty and improves the information ratio on the long-only book.
2. **Replaced linear drawdown penalty (adj_c / roll_max) with an exponential decay of the distance to peak (e.g., exp(4 * (adj_c / roll_max - 1))).** — Non-linear penalties better isolate high-conviction names near their peaks; by making the penalty steeper for deeper drawdowns, it prevents the book from holding 'trapped' names, improving the Martin ratio.

