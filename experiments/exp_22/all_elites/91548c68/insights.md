# Factor `91548c68` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c318abb5`; explore=`4070d689`; inspirations=`118ecb48`, `b83df515`

## Why this mutation
I introduced a volatility-adjusted microstructure signal using the Parkinson range as a cleaner liquidity proxy than simple high/low ratios, while adding an overnight gap return component (Open-Close) to exploit idiosyncratic overnight anomalies. By incorporating a decay-linear smoothing mechanism, I address the high signal autocorrelation observed in the parent while maintaining the robustness of its momentum component.

## Insights used
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [turnover_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated Parkinson range-based volatility scaling for liquidity signals.** — Parkinson range (High/Low) provides a more robust estimate of intraday volatility than simple STD on returns, helping to dampen noise in the microstructure component and improve risk-adjusted rankings.
2. **Added an overnight gap return feature (Open vs Close).** — Capturing the overnight return behavior provides an orthogonal signal to existing momentum, allowing the strategy to diversify its source of alpha beyond simple daytime trends.
3. **Switched from static EMA to DECAYLINEAR smoothing.** — DECAYLINEAR weighting provides more recency-focused smoothing than EMA, helping to reduce the 0.993 autocorrelation while maintaining sufficient persistence to lower turnover costs.

