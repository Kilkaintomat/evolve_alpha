# Factor `5883c1be` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d6dca84c`; explore=`fa22de3e`; inspirations=`8fefb0b8`, `9f790892`

## Why this mutation
The factor currently suffers from high turnover and stagnant signals due to long windows. I shortened the lookback windows to capture transient liquidity-driven alpha and replaced raw correlation with a cross-sectional ZSCORE-based liquidity tilt to improve signal distribution and reduce style correlation.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Shortened lookback windows for liquidity and volatility measures from 20 to 5-10 days to increase signal sensitivity.** — Longer windows were causing the model to miss transient liquidity shocks in the MOEX market; faster signals allow for quicker adaptation to microstructure changes.
2. **Replaced raw ranking of correlations with a cross-sectional ZSCORE of the liquidity-adjusted signal.** — ZSCORE normalization ensures a uniform distribution of values across the cross-section, mitigating the impact of extreme outliers and improving the signal-to-noise ratio.
3. **Integrated an adjustable weight for the overnight gap component by multiplying it with a short-term volatility dampener.** — Dynamic weighting of the gap component helps to de-emphasize signals during high-volatility regimes where mean reversion is less reliable, improving the robustness of the ranking.

