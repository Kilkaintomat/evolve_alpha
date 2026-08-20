# Factor `bd297078` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`856b7297`; explore=`d72c9034`; inspirations=`5b023ca6`, `5da6211e`

## Why this mutation
This mutation preserves the robust residual-momentum mechanism while introducing a macro-regime interaction using USDRUB trends to modulate signal conviction, directly addressing the style-cloning and inconsistency risks identified in the insights.

## Insights used
- [strategy_mutation][harmful][high]
- [style_diversification][rigid][high]
- [mechanism_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a macro-regime modulator by multiplying the core signal by the 20-day trend of USDRUB.** — By scaling the factor with a macro-regime proxy (USDRUB), we bias the signal towards regimes where historical alpha drivers persist, reducing style correlation and improving consistent performance (martin_recency).
2. **Extended the Amihud illiquidity median window from 60 to 120 bars.** — Lengthening this window provides a more stable estimate of liquidity-related microstructure frictions, reducing high-frequency noise and improving signal persistence.

