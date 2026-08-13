# Factor `0d63d692` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1a95d1e9`; explore=`a769ec44`; inspirations=`7dd1a8e7`, `ff58441d`

## Why this mutation
The current factor suffers from high style correlation and excessive turnover due to redundant smoothing and broad volatility metrics. By introducing a relative liquidity gap mechanism and refining the volatility regime filter to a faster 20-day horizon, I dampen noise and improve signal specificity while maintaining the proven residual momentum core.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][fragile][high]
- [strategy_mutation][neutral][medium]

## Concrete changes from the parent
1. **Implemented a relative liquidity gap mechanism using a 60-day turnover comparison.** — Adding a liquidity-driven reversal component helps capture microstructure alpha that is uncorrelated with traditional momentum, diversifying the strategy and reducing style_max_corr.
2. **Refined macro-regime volatility filters from 120-day to 20-day windows.** — Shorter windows allow the factor to react more dynamically to market regime shifts, improving the consistency of risk adjustments and reducing the lag in signal response.
3. **Replaced the path-quality metric with a non-volatility-based approach (skewness).** — Moving away from volatility-based filters helps lower the style correlation with canonical volatility factors, directly addressing the high style_max_corr issue.

