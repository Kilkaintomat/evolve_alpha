# Factor `37d047de` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3adc06e7`; explore=`df9d7a7d`; inspirations=`b1dcc58a`, `7d5947c2`

## Why this mutation
The prior factor suffers from excessive signal turnover due to overly sensitive 20-bar decay, eroding fitness via the turnover penalty. I have introduced a liquidity-weighted adaptive smoothing mechanism and increased decay intervals to 120 bars, stabilizing the signal while preserving the effective microstructure-reversal logic.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Increased decay intervals from 20 bars to 120 bars and applied robust rank-based normalization.** — This stabilizes the signal, significantly reducing the churn that caused a massive turnover penalty in the previous version, while maintaining the predictive power of the microstructure pressure signals.
2. **Replaced ZSCORE with RANK for normalization of the pressure signal.** — ZSCORE over-amplifies noise in volatile assets; RANK provides a robust, distribution-agnostic normalization that improves signal reliability across the entire cross-section.

