# Factor `567fe592` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ec6ba8e`; explore=`ca907563`; inspirations=`628f8741`, `d5b5512c`

## Why this mutation
The current factor suffers from high signal turnover (30.1) and poor Martin_recency (-2.825). I am introducing an abnormal volume growth mechanism to capture liquidity-driven return dispersion and applying a non-linear power transform (SIGNEDPOWER) to volatility scaling for better tail-risk suppression, while maintaining the proven gap and trend components.

## Insights used
- strategy_mutation[beneficial][high]
- strategy_mutation[beneficial][medium]
- strategy_mutation[beneficial][medium]

## Concrete changes from the parent
1. **Replaced simple volume-weighted momentum with a liquidity-driven dispersion mechanism using abnormal volume growth.** — Abnormal volume growth (current volume / moving average) is a more robust proxy for institutional activity than simple volume-weighted returns, which can be noisy; this should stabilize the signal and improve PnL quality.
2. **Introduced SIGNEDPOWER as a non-linear scaling operator for volatility-adjusted ranking.** — Applying a power transform to the volatility denominator significantly penalizes high-risk, unstable names more aggressively than linear scaling, which is crucial for improving the Martin_recency metric.
3. **Adjusted DECAYLINEAR windows toward a balanced 120/240 profile.** — The previous 240/480 windows were too slow for the current market regime (as evidenced by PnL degradation). Moving to 120/240 balances persistence with necessary responsiveness to fresh information.

