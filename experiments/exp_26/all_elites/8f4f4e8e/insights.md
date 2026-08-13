# Factor `8f4f4e8e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41b2adb7`; explore=`9a4448fb`; inspirations=`a0fe1db4`, `4c2a085a`

## Why this mutation
This mutation preserves the VWAP pressure and gap-based alpha components while introducing a liquidity-beta adjustment (Amihud-proxy) to stabilize the short leg of the beta-neutral book. We reduced the decay window and smoothed the volatility dampener to improve recency-weighted Martin ratio and address the signal inconsistency observed in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Introduced an adaptive liquidity-based interaction term to modulate signal intensity by recent turnover and price-volume correlation.** — Adding a liquidity-beta proxy (Amihud-style adjustment) helps price the liquidity risk of the short leg, reducing turnover-related costs while maintaining rank-consistent alpha.
2. **Refined the DECAYLINEAR window from 45 to 25 bars and transitioned the Parkinson dampener to an EWMA-smoothed adaptive regime detector.** — Shortening the decay improves the recency-weighted metrics (RankICIR_recency), and smoothing the dampener prevents artificial signal suppression during moderate volatility regimes.

