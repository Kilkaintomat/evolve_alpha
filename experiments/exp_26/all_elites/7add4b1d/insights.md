# Factor `7add4b1d` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`716cb3e1`; explore=`9f98c5bd`; inspirations=`79743b89`, `742c3cb6`

## Why this mutation
The signal turnover of 245 is excessively high, leading to a significant turnover penalty. I am refining the mechanism by significantly smoothing the EMA windows and drastically reducing the weight of the noisy micro-reversion component to stabilize the ranking and improve net fitness.

## Insights used
- The signal turnover (245) causes a heavy turnover regularizer penalty (0.612). The factor reacts too fast; increasing the EMA window for 'trend' and 'micro_reversion' will lower turnover and improve net fitness.
- The 'micro_reversion' (close/vwap) currently carries a -0.4 weight in raw_signal. Given the 4.0 bar IC decay, the reversion component is likely over-weighted, causing unnecessary churn. Reduce the weight to -0.2.
- The 'parkinson' volatility dampener is applied as 1/(1+var). Given the high turnover, the current dampening is insufficient. Apply a stronger, rank-based volatility adjustment to stabilize the ranking.

## Concrete changes from the parent
1. **Increased EMA smoothing windows and reduced weight of mean-reversion components.** — Extending the trend window from 80 to 250 bars and cutting the reversion weight from -0.4 to -0.1 significantly reduces turnover churn and prevents the factor from overreacting to noise in the micro-structure.
2. **Upgraded volatility dampening to a rank-based non-linear penalty.** — Replacing the simple variance inverse with a rank-based dampener ensures that only the least volatile assets are prioritized, improving the Martin ratio and providing a more robust filter against volatility-driven drawdown.

