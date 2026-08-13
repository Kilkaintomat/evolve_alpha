# Factor `ee828370` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eaecdc1c`; explore=`0599a098`; inspirations=`7cf4b230`, `279b7409`

## Why this mutation
The model preserves proven liquidity and trend-following mechanisms while introducing volatility-adjusted normalization to dampen signal noise and reduce turnover. By refining the directional bias and incorporating a more robust REGBETA window, the signal better isolates idiosyncratic alpha as suggested by the insights.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][beneficial][medium]
- [policy_bias_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Adjusted the directional count window to 20 bars and applied volatility-adjusted normalization.** — Extending the window reduces signal churn and noise, while volatility-adjustment ensures the signal reacts more predictably to outlier price swings.
2. **Updated the REGBETA window from 250 to 60 days.** — A shorter window allows beta estimates to capture time-varying market exposure more accurately, improving the residualization of market-wide noise.

