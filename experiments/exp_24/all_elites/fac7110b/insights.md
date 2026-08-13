# Factor `fac7110b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`af7c81a8`; explore=`890ecd5e`; inspirations=`7cf4b230`, `6c809fd7`

## Why this mutation
This mutation pivots the program from a noisy, high-churn liquidity signal to a more robust, path-quality informed rank by integrating 'Distance to 252-day High' (a path-quality metric) and using a smoothed, residualized liquidity indicator. By residualizing the microstructure features against the market return and extending the smoothing window, the strategy targets more persistent stock-specific alpha while reducing turnover regularizer costs.

## Insights used
- strategy_mutation[beneficial][high]
- mechanism_expansion[beneficial][high]
- policy_bias_optimization[harmful][high]

## Concrete changes from the parent
1. **Integrated a path-quality feature 'Distance to 252-day High' to complement microstructure signals.** — Distance to high provides a long-term momentum anchor that is distinct from short-term microstructure noise, helping to break style correlations and improve signal robustness.
2. **Replaced raw ranking with a residualized liquidity signal using REGBETA.** — Residualization against market returns ensures the signal focuses on idiosyncratic liquidity dynamics, directly addressing the negative b2_net_pnl observed in parent 2.
3. **Increased signal smoothing to 120 days and replaced binary regime filtering with a continuous tanh mapping.** — Longer smoothing windows and continuous regime transitions significantly reduce signal turnover and prevent sharp factor discontinuities, addressing the high turnover and churn issues.

