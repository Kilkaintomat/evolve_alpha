# Factor `f253083c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3f82ccbd`; explore=`f82bf971`; inspirations=`82c9b3ff`, `8463c9f7`

## Why this mutation
The mutation improves signal persistence by moving from a high-churn microstructure signal to a multi-day trend component, addressing the turnover regularizer drag identified in lineage. By combining a 40-day EWMA of price-VWAP deviation with a rolling correlation between turnover and returns, the factor targets liquid, trending names while penalizing high-churn lottery stocks.

## Insights used
- feature_engineering
- turnover_optimization
- liquidity_interaction

## Concrete changes from the parent
1. **Increased signal smoothing horizon using EWMA (alpha=0.025, ~40-day) to replace short-term decay windows.** — High signal turnover (101.0 annual) was identified as a primary drag on fitness. Extending the smoothing horizon effectively reduces turnover regularizer costs and aligns the factor with more stable, persistent price trends.
2. **Integrated liquidity-weighted ranking by scaling the microstructure alpha by the ratio of current turnover to 60-day median turnover.** — This liquidity interaction prioritizes names with abnormal, sustainable volume, filtering out illiquid stocks that contribute noise to the ranking and increasing the robustness of the microstructure signal.

