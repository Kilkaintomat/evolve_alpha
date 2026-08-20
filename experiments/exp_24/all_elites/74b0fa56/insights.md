# Factor `74b0fa56` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f7fa82e9`; explore=`0195e4f0`; inspirations=`d662eb15`, `58311449`

## Why this mutation
The mutation addresses the high turnover penalty by significantly increasing EMA smoothing to reduce churn and implements a 252-day lookback for dividend seasonality to capture structural rather than noisy signals. Additionally, it introduces an institutional liquidity filter to better differentiate retail-driven noise from true microstructure anomalies, aiming to improve risk-adjusted returns.

## Insights used
- [strategy_mutation][harmful][high]
- [policy_bias_optimization][beneficial][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Increased signal smoothing by extending the EMA window from 63 to 126 bars.** — High annual turnover (46.8) was identified as the primary fitness drain; a slower EMA reduces active churn, lowering the turnover regularizer penalty.
2. **Replaced short-term dividend rolling mean with a 252-day lookback.** — Short-term averages capture noise; a 252-day window aligns with annual seasonality, providing a more structural anchor for the dividend signal.
3. **Introduced a liquidity interaction term using turnover (volume/shares_out).** — Combining volume with share-relative turnover better distinguishes between high-volume retail noise and institutional liquidity constraints, refining the signal quality.

