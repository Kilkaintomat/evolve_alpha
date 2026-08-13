# Factor `3c1dbc70` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f7fd1e3a`; explore=`6ce92d29`; inspirations=`64a9f372`, `4ab2ded5`

## Why this mutation
The factor currently suffers from high style correlation and poor Martin recency. I am introducing a liquidity-shock metric (relative turnover) and replacing the static trend components with a dynamic volatility-adjusted structure to improve regime robustness and decouple from standard momentum.

## Insights used
- style_diversification
- microstructure_expansion
- mechanism_mutation

## Concrete changes from the parent
1. **Introduced liquidity shock metric: relative turnover (current volume / 60-day median volume).** — This captures structural volume anomalies that indicate potential liquidity exhaustion or institutional accumulation, adding uncorrelated alpha to the residual-momentum blend.
2. **Replaced static summation with a volatility-adjusted rank interaction.** — Using a 20-day Parkinson-weighted scalar inside the rank-space allows the model to dynamically de-emphasize high-noise segments, directly addressing the poor Martin recency caused by inconsistent performance across regimes.

