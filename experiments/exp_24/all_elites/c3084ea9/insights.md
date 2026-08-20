# Factor `c3084ea9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0d6ac053`; explore=`7905fd19`; inspirations=`cad0125d`, `3e959552`

## Why this mutation
This mutation preserves the microstructure signal logic but significantly stabilizes the ranking by aligning all rolling windows to a uniform 120-bar span. By introducing a macro-conditioned regime mask and a more robust intraday vs overnight signal decomposition, we expect to reduce signal turnover and improve the consistency of the risk-adjusted returns.

## Insights used
- turnover_regularization[beneficial][high]
- parameter_tuning[rigid][low]
- strategy_mutation[beneficial][high]

## Concrete changes from the parent
1. **Standardized all rolling window operations to a consistent 120-bar span.** — Aligning windows to 120 bars reduces signal noise and ensures that the trend, volatility, and smoothing components operate on the same informational horizon, which improves rank stability.
2. **Integrated an intraday vs overnight signal decomposition.** — Separating signals into overnight gap behavior and intraday price-volume divergence improves diversification and captures distinct microstructure anomalies.
3. **Enhanced regime-mask with USDRUB volatility interaction.** — Adding macro-volatility context to the regime mask filters out systemic noise during high-volatility macro periods, directly addressing the martin_recency issues.

