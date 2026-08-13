# Factor `896bf3b1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3f6bbff0`; explore=`31dead2b`; inspirations=`342dcb53`, `4b0b170b`

## Why this mutation
I am introducing a path-quality constraint using RSQUARE_T of momentum to filter out noisy trends, while refining the signal with a 3-day reversal window to capture microstructure frictions as suggested. This combination balances the need for stable momentum (persistence) with adaptive short-term reversal (liquidity provision).

## Insights used
- [mechanism_design][beneficial][medium]: Introduce a 'path quality' constraint using trend R^2 (RSQUARE_T) of the 22-day momentum.
- [threshold_tuning][fragile][low]: The reversal component currently uses a 5-day window. Given the ic_decay_horizon of 21.5, explore shortening the reversal window to 3 days to better capture short-term liquidity-providing anomalies.
- [turnover_optimization][rigid][medium]: The 60-day EMA induces extreme rank autocorrelation (0.984), resulting in high annual turnover (30.5). Reduce the EMA window to 20-30 to allow faster adaptation without sacrificing the low turnover required for fitness.

## Concrete changes from the parent
1. **Implemented a path-quality filter by multiplying the momentum signal by the trend R-squared (RSQUARE_T) of 22-day returns.** — High R-squared trends are more structural and persistent, reducing reliance on noisy, transient price movements and improving tail performance.
2. **Shortened the reversal window from 5 to 3 days and reduced the EMA smoothing window from 60 to 30 days.** — These changes allow the factor to react faster to short-term liquidity shocks and reduce excessive rank autocorrelation, balancing responsiveness with turnover costs.

