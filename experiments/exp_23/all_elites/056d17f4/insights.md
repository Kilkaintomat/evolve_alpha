# Factor `056d17f4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`344fed6a`; explore=`d73067c4`; inspirations=`3a7e6b39`, `ee8aba9c`

## Why this mutation
This mutation introduces a volume-price correlation signal to capture liquidity-driven price pressure, addressing the identified need for an underexplored mechanism. It also replaces the rigid Parkinson-based regime gate with a more robust 252-day log-volatility decay and softens the Amihud gate to improve signal coverage, aiming to stabilize the book and enhance martin_recency.

## Insights used
- strategy_mutation
- policy_bias_optimization
- structure_innovation

## Concrete changes from the parent
1. **Integration of volume-price correlation as a liquidity-driven price pressure signal.** — Adding CORR(ret, volume, 20) helps capture microstructural price pressure dynamics, which are distinct from momentum and reversal, improving diversification and potentially book performance.
2. **Replacement of the Parkinson-squared regime gate with a 252-day log-volatility decay filter.** — The previous Parkinson-squared approach was unstable. A long-memory log-volatility filter provides a more stable, low-frequency regime modulation that is less prone to noise-driven signal clipping.

