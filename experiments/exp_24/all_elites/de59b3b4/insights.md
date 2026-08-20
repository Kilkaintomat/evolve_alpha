# Factor `de59b3b4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e2237077`; explore=`5468d356`; inspirations=`aea206d9`, `7095635a`

## Why this mutation
The refined strategy addresses the critical signal decay (horizon of 1.0) by replacing the slow 252-day EMA with a 60-day DECAYLINEAR, which aligns with recent information flow. It introduces a microstructure-aware overnight-intraday correlation component, as suggested by the family lineage, to capture reversals more accurately than the previous isolated gap signal.

## Insights used
- [signal_decay][harmful][high]
- [mechanism_expansion][beneficial][high]
- [parameter_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced the slow 252-day EMA with a 60-day DECAYLINEAR for signal smoothing.** — The 252-day window caused excessive lag and high turnover relative to the actual signal decay horizon of 1.0; a 60-day DECAYLINEAR better captures recent information while maintaining acceptable churn.
2. **Introduced an overnight-intraday decomposition by correlating the overnight gap with previous intraday returns.** — Isolated overnight gaps are noisy. Correlating them with the prior open-to-close return helps detect microstructure-driven reversals, providing a more robust signal source.
3. **Shortened the rolling window for Amihud and trend consistency from 60 to 20 days.** — Longer windows (60 days) were unresponsive to the 1-day information decay characteristic of the current alpha; shorter windows improve reactivity to changing liquidity and trend regimes.

