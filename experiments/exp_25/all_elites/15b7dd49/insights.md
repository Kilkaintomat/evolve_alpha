# Factor `15b7dd49` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e2d4d08a`; explore=`38c38d20`; inspirations=`6788978b`, `775c3483`

## Why this mutation
The parent factor failed due to excessive turnover and noisy power-law scaling of microstructure variables. This mutation replaces the brittle exponentiation with a robust, volume-weighted liquidity-risk signal that uses a longer-horizon Amihud-style illiquidity measure to filter for stable quality, thereby aligning with the 'Computational Reinvention' archetype's goal of introducing structural stability.

## Insights used
- [strategy_mutation][harmful][high]: Factor exhibits high turnover (186.7) and short information decay (1.0). Power-based rank correlation leads to noisy signals; replace exponentiation logic with linear combination or orthogonal projections to stabilize ranking.
- [new_mechanism][beneficial][high]: Integrate liquidity-beta (correlation of individual turnover with IMOEX volume) or Amihud illiquidity measures. The current price-volume mix is failing to capture meaningful residual edge.
- [policy_bias][harmful][high]: The power operation (base ** expo) introduces extreme values in the cross-section. Use ZSCORE or simpler linear ranking to improve the distribution of factor values and reduce MDD.

## Concrete changes from the parent
1. **Replaced non-linear exponentiation with a linear combination of liquidity and price-momentum metrics.** — Exponential scaling created extreme cross-sectional values susceptible to noise; linear combinations provide a more stable and interpretable ranking surface.
2. **Integrated an Amihud-style illiquidity proxy (absolute price return divided by volume) to capture liquidity-risk premia.** — Microstructure edge is often embedded in the cost of liquidity; Amihud metrics explicitly model the price impact of trading, which provides a more robust signal than raw price-volume correlations.

