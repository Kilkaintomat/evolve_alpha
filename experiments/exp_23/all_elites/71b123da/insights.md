# Factor `71b123da` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`159efd09`; explore=`07eb98bd`; inspirations=`ef9dbd23`, `0b4d1f2d`

## Why this mutation
I am introducing a cross-sectional interaction mechanism between overnight gap and relative turnover to replace the slow-moving trend factor, addressing the high factor_autocorr_raw. By incorporating a volatility-normalized Parkinson range as a denominator for the microstructure signal, I aim to improve tail-risk consistency and reduce the negative martin_recency observed in recent iterations.

## Insights used
- strategy_mutation
- policy_bias_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced additive momentum components with a cross-sectional product of overnight gap and relative turnover rank.** — Moving from additive momentum to a multiplicative interaction of microstructure components forces the factor to identify stocks where overnight price pressure coincides with liquidity shifts, reducing style correlation with momentum clones.
2. **Implemented a Parkinson range volatility denominator with a 20-day decay.** — Replacing standard deviations with Parkinson-based range volatility provides a more robust estimate of daily price dispersion, helping to stabilize the signal during high-noise regimes that previously caused drawdowns.

