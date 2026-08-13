# Factor `4e778f3f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`623b3342`; explore=`ef55990d`; inspirations=`5bc6d64f`, `f2eadeff`

## Why this mutation
This mutation targets the excessive turnover and inconsistent recent performance identified in the lineage by replacing the short 15-day EMA with a robust 50-day DECAYLINEAR to improve persistence. It also incorporates a liquidity-conditioned reversal mechanism to replace the noisy Parkinson-based logic, aiming to align with the recommendation for more reliable microstructure signals.

## Insights used
- [turnover_reduction][harmful][high]
- [mechanism_overhaul][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Increased signal smoothing from 15-day EMA to 50-day DECAYLINEAR.** — High autocorr (0.966) and excessive turnover (47.6) suggest the signal is too reactive; longer decay-weighted smoothing improves signal stability and reduces trading costs.
2. **Replaced Parkinson-based volatility gate with an Amihud-liquidity interaction.** — Parkinson range was identified as a noisy gate; replacing it with a liquidity-conditioned reversal mechanism directly targets the microstructure frictions and allows for better tail-signal construction.

