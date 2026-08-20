# Factor `b56c414b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5da4b2fc`; explore=`f3b40d0f`; inspirations=`b5e442a2`, `8d485223`

## Why this mutation
The signal significantly suffers from high turnover and excessive smoothing despite promising PnL characteristics. I am replacing the heavy 60-bar EMA with a more responsive 15-bar DECAYLINEAR to improve agility, and incorporating a volatility-adaptive scaling mechanism using the range, which acts as a stabilizer against noisy regimes.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the 60-bar EMA smoothing with a 15-bar DECAYLINEAR transformation.** — The previous 60-bar EMA was too sluggish, causing the signal to lag significantly behind price changes and resulting in high rank autocorrelation. A 15-bar DECAYLINEAR window increases responsiveness to market shocks, helping to capture alpha before it decays.
2. **Introduced volatility scaling using the Parkinson range ratio.** — Normalizing the signal by comparing short-term (5-bar) to long-term (60-bar) volatility allows the factor to downweight signals in high-volatility, low-information regimes, reducing drawdowns and improving the risk-adjusted performance of the beta-neutral book.

