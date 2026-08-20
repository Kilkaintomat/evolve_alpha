# Factor `7578c63a` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`fdd691d9`; explore=`7d3c4c32`; inspirations=`342dcb53`, `9333400d`

## Why this mutation
I am shifting the mechanism away from generic beta-neutrality and high-turnover price-volume correlations toward macro-conditioned liquidity shocks to reduce style crowding and improve persistent alpha decay. This approach addresses the high signal turnover and poor beta-neutral book performance while leveraging the proven stability of longer-window DECAYLINEAR smoothing.

## Insights used
- [strategy_mutation][harmful][high]: The factor has high signal turnover (79.3) and high correlation to style (0.878). The beta-neutral book (B2) performs poorly (-0.2743). Shift mechanism toward macro-conditioned tilts to reduce style crowding.
- [parameter_tuning][beneficial][medium]: Factor autocorrelation (0.881) is near the 0.9 threshold. Increasing the DECAYLINEAR smoothing window from 60 to 120-180 bars will lower turnover and improve the turnover regularizer penalty.
- [strategy_mutation][fragile][medium]: Parkinson volatility scaling (0.465 MDD) is ineffective for stabilizing path quality. Replace the inverse volatility weighting with a ZSCORE of moving-average range-vol to limit extreme signal blowups.

## Concrete changes from the parent
1. **Integrated macro-conditioned tilt and extended smoothing window.** — Replacing generic beta-neutralization with a USDRUB-based regime signal reduces style crowding, while increasing the DECAYLINEAR window to 120 bars stabilizes the factor and lowers the turnover regularizer penalty.
2. **Replaced inverse Parkinson-volatility weighting with ZSCORE of moving average range-vol.** — Standardizing the range volatility via ZSCORE prevents extreme factor blowups that occur when inverse scaling hits small-denominator noise, which stabilizes the path quality.

