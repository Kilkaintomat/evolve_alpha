# Factor `2d3a2067` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`766924ba`; explore=`6ac45ba5`; inspirations=`08b9a653`, `864e5b8a`

## Why this mutation
This mutation preserves the additive composite signal structure but introduces an overnight/intraday volatility term structure to differentiate the mechanism from pure momentum. By replacing the noisy 20-day gap EMA with a volatility-weighted return measure, we reduce signal churn and enhance the structural alpha content as indicated by the style_max_corr insights.

## Insights used
- style_diversification
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Replaced the noisy gap EMA with an overnight/intraday volatility term structure component, specifically (High-Low)/Close, to differentiate the alpha from simple momentum.** — High/Low range volatility captures intraday information diffusion patterns that are distinct from pure trend-following, helping reduce style correlation with standard momentum factors.
2. **Increased signal decay and smoothing depth by utilizing a 60-day DECAYLINEAR aggregate instead of 20.** — The longer decay window reduces signal turnover and focuses the ranking on persistent structural anomalies, aligning better with the target turnover profile and reducing regularizer costs.

