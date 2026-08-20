# Factor `b35d0c0c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`29172755`; explore=`df9d7a7d`; inspirations=`3adc06e7`, `2570b99c`

## Why this mutation
The mutation addresses excessive turnover and poor IC by replacing the high-churn, noisy signals with a more robust, lower-frequency mechanism. By combining price-VWAP divergence with a decay-smoothed abnormal turnover filter, we force the ranking to prioritize structural liquidity and price exhaustion rather than transient daily noise.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_regularization][rigid][high]
- [mechanism_design][beneficial][high]

## Concrete changes from the parent
1. **Implemented a combined price-VWAP divergence and abnormal turnover signal smoothed by a 60-bar decay window.** — This change reduces the signal frequency to align with a more stable turnover budget (target < 100), avoiding the high-churn penalty associated with pure daily microstructure signals.
2. **Replaced raw ZSCORE/RANK combinations with a decay-weighted interaction of abnormal turnover and pressure.** — Decoupling the information components and applying long-horizon decay (60 bars) significantly improves the signal-to-noise ratio and reduces the sensitivity to single-day extreme values, leading to better Rank IC persistence.

