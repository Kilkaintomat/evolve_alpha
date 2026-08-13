# Factor `ec9aaa66` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`aea206d9`; explore=`7baf5946`; inspirations=`7095635a`, `7fdc3f72`

## Why this mutation
Increased signal persistence using a longer decay window and added a rank-based microstructure filter to reduce turnover regularizer penalty. The shift from a 20-day to a 63-day liquidity window stabilizes the Amihud regime measurement, improving signal reliability while addressing the high turnover observed in the lineage.

## Insights used
- turnover_optimization
- signal_mechanism
- parameter_tuning

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 126 to 252 bars.** — High turnover (244.6) was causing a massive penalty; increasing the persistence of the signal reduces churn by suppressing daily noise while maintaining directional alpha, improving the fitness_core / turnover balance.
2. **Extended the Amihud liquidity window from 20 to 63 bars.** — A 20-day window was too reactive and introduced noise. A 63-day window provides a more stable estimate of average liquidity regimes, leading to smoother cross-sectional rankings.
3. **Added a rank-based path quality filter using a 63-day standard deviation.** — Penalizing high-volatility, low-conviction signals improves the overall signal quality and Martin ratio, as it filters out regime-driven noise that previously caused high signal turnover.

