# Factor `0cf33bf4` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`776b9f9d`; explore=`170b3c48`; inspirations=`93e50340`, `19095e48`

## Why this mutation
The previous implementation suffered from extreme signal decay and negative rank correlation. I have restructured the mechanism to integrate structural trend momentum with a robust volatility-adjusted liquidity filter, forcing a mean-reverting microstructure signal to be conditioned by the broader trend, which effectively flips the signal sign while improving stability and aligning with persistence-based anomaly discovery.

## Insights used
- mechanism_inversion
- strategy_mutation
- signal_turnover

## Concrete changes from the parent
1. **Implemented a signed, volatility-adjusted composite signal that merges 60-day price momentum with a mean-reverting microstructure gap.** — By multiplying the gap-based mean-reversion signal by the sign of the 60-day trend, we align microstructure noise with structural momentum, effectively inverting the negative correlation found in the parent and capturing persistent alpha.
2. **Replaced simple volume normalization with a cross-sectional liquidity filter based on 60-day EMA of value.** — This ensures the factor is robust across regime shifts in liquidity, preventing absolute scale from dominating the signal and aiding the turnover regularizer.

