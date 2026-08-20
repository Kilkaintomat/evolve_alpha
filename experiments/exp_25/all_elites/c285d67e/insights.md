# Factor `c285d67e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6788978b`; explore=`38c38d20`; inspirations=`c3c2984d`, `a1b6756c`

## Why this mutation
The mutated program fuses the VWAP-deviation microstructure signal (from Parent 1) with an Amihud-liquidity measure (inspired by Inspiration 2) to condition the signal quality. By replacing the noisy power-based correlation structure of Parent 2 with a robust linear combination and Z-score normalization, we expect to stabilize the ranking and reduce the excessive turnover observed in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][high]
- [policy_bias][harmful][high]

## Concrete changes from the parent
1. **Integrated Amihud liquidity-based normalization for VWAP-pressure signals.** — Conditioning price-based signals on liquidity (Amihud) helps differentiate between alpha-generating price deviations and those driven by execution friction or low-liquidity noise.
2. **Replaced non-linear power operations with stable linear combination and Z-score normalization.** — Non-linear transformations like base**expo often yield extreme cross-sectional outliers; linear combinations followed by Z-scoring ensure a more Gaussian distribution, which is usually more stable for ranking.

