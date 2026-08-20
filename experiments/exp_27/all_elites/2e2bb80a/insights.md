# Factor `2e2bb80a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9ff08546`; explore=`9fb59d52`; inspirations=`413b2e9d`, `06010277`

## Why this mutation
This mutation preserves the liquidity-conditioned microstructure signal while addressing the beta-tilt and signal volatility by incorporating an explicit beta-residual component and intensifying the macro-regime filtering through USDRUB trend alignment. These changes address the observed failure of the B2 book by ensuring the signal is orthogonalized to the market and responsive to FX regime shifts.

## Insights used
- strategy_mutation
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Integrated an explicit beta-residual component and macro-regime filter.** — Subtracting beta-residual returns ensures the factor is market-neutral by construction, and multiplying by the USDRUB 60-bar trend aligns the factor with FX-sensitive regimes, directly addressing the poor B2 performance.
2. **Reduced smoothing window and enhanced volatility normalization.** — Shortening the DECAYLINEAR window from 60 to 30 bars improves alpha responsiveness, while using Parkinson volatility to scale the gap signal prevents the signal from being dominated by high-volatility outlier bars.

