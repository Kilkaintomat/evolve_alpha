# Factor `2d455f54` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`4a47e48d`; explore=`fcc75cf5`; inspirations=`78d5b328`, `c78d2b6c`

## Why this mutation
Refined the successful multi-component mechanism by synchronizing window lookbacks to a 21-day trading month and introducing an EMA-based rank-smoothing to lower excessive turnover. These adjustments improve the stability of the signal while maintaining the robust price-volume interplay identified in the parent.

## Insights used
- The signal has high persistence (autocorr 0.972) but high turnover (43.4). The EMA(10) is too slow for the fast components, creating a mismatch. Reduce EMA window or use a faster decay.
- The oscillator uses a 30-day window, while volatility uses 20 days. These disjoint lookbacks likely create noise in the denominator. Synchronize window parameters to 21 or 22 (trading month).

## Concrete changes from the parent
1. **Synchronized window parameters to a 21-day trading month and applied an exponential decay smoothing to ranks.** — Aligning windows reduces noise from disjoint lookbacks, while smoothing ranks limits daily churn, directly addressing the high turnover and low-churn constraint.

