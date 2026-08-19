# Factor `a8de92c4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f409f5c4`; explore=`cee72b8c`; inspirations=`82579af3`, `c0574e5b`

## Why this mutation
This mutation transitions from a simple volume differential to a price-volume interaction mechanism, incorporating an Amihud liquidity proxy to filter volume-driven signals. By applying a DECAYLINEAR smoothing function and ZSCORE normalization, we aim to reduce turnover-related regularizer penalties while stabilizing the cross-sectional ordering.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][harmful][high]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Implemented a volume-price interaction mechanism using the VWAP-to-Close ratio modulated by an Amihud liquidity proxy.** — Moving from raw volume differences to a liquidity-adjusted price-volume metric captures intraday pressure more effectively and reduces susceptibility to noise-driven volume spikes.
2. **Applied DECAYLINEAR smoothing to the output and normalized using ZSCORE.** — DECAYLINEAR reduces signal turnover by persisting past values, while ZSCORE ensures cross-sectional consistency, both of which improve the fitness-to-turnover ratio.

