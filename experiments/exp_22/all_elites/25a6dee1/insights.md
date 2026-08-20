# Factor `25a6dee1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9dad1680`; explore=`d7afff91`; inspirations=`cf1fd631`, `0dadda3e`

## Why this mutation
This mutation preserves the trend linearity mechanism while addressing the high turnover and liquidity issues identified in the parent. By integrating an Amihud-based liquidity measure and extending the reversal window, we stabilize the factor and improve its risk-adjusted signal quality.

## Insights used
- strategy_mutation]beneficial]high
- threshold_tuning]fragile]medium
- strategy_mutation]beneficial]medium

## Concrete changes from the parent
1. **Replaced simple volume ranking with Amihud liquidity measure (return/value) to better isolate noise-to-signal.** — Standard volume ranking overestimates liquidity for volatile, noisy names. Amihud provides a more robust estimate of microstructure friction, leading to better factor quality.
2. **Extended reversal window from 5 to 21 bars and applied SIGNEDPOWER to dampen outlier influence.** — Expanding the reversal horizon reduces turnover (annualized 122.0 previously) while non-linear transformation mitigates the impact of volatility spikes.

