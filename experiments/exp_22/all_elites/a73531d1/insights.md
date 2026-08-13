# Factor `a73531d1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c685422c`; explore=`78f396d3`; inspirations=`4adcf804`, `2dcd247e`

## Why this mutation
This factor combines a microstructure-based liquidity signal (Amihud) with a long-term trend residual to improve consistency and reduce turnover. I transitioned from a simple price-curvature indicator to a robust, beta-neutralized, volume-weighted anomaly to address the identified high crowding and turnover issues.

## Insights used
- [mechanism_selection]
- [strategy_mutation]
- [signal_decomposition]

## Concrete changes from the parent
1. **Implemented beta-neutralization for the core signal using a trailing OLS residualization.** — Residualizing against the market return prevents the factor from simply capturing market beta, which improves the signal's information content (RankIC) and ensures the strategy earns stock-specific premium.
2. **Added a volume-weighted Amihud liquidity component to the signal definition.** — Integrating Amihud provides a microstructure-based anomaly that is distinct from simple momentum/reversal patterns, reducing style correlation and library crowding.
3. **Applied long-term smoothing via decay-weighted moving averages to the final factor.** — Smoothing reduces the high turnover observed in the parent strategy, decreasing the turnover regularizer and improving the long-term sustainability of the signal.

