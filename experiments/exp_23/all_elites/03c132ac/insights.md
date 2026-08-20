# Factor `03c132ac` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`781a1748`; explore=`4b0b170b`; inspirations=`3f6bbff0`, `342dcb53`

## Why this mutation
I will improve the signal-to-noise ratio by replacing the static 252-day momentum decay with a shorter, more responsive window, and refine the liquidity filter to improve coverage. These changes address the high signal turnover and poor RankICIR observed in the lineage while maintaining the beneficial macro-regime filtering mechanism.

## Insights used
- [turnover_reduction][beneficial][high]
- [liquidity_filter][beneficial][low]

## Concrete changes from the parent
1. **Reduced the momentum decay window from 252 to 90 days to increase signal responsiveness and improve rank predictive power.** — The 252-day window was found to be overly static, leading to signal stagnation and lower RankICIR; shorter windows capture more recent regimes, improving performance in changing market cycles.
2. **Relaxed the liquidity filter from a 0.5 quantile threshold to a 0.3 quantile threshold.** — The previous 0.5 threshold was excessively restrictive, negatively impacting coverage and potentially increasing turnover by forcing signal recalculations; a 0.3 threshold provides a better balance between liquidity and cross-sectional breadth.

