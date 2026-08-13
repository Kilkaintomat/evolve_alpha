# Factor `732c2d24` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5933c190`; explore=`54000799`; inspirations=`828973d3`, `0599a098`

## Why this mutation
Increased the smoothing lookback and tuned regime sensitivities to address turnover costs while preserving the structural microstructure edge. By adjusting the regime filter and smoothing window, the signal avoids high-frequency noise and achieves higher persistence, directly improving the recency-weighted fitness.

## Insights used
- [parameter_tuning][beneficial][high]: Turnover is 14.0, exceeding the target of 10.0.
- [strategy_mutation][beneficial][medium]: The market regime filter (tanh factor) is currently too sharp (multiplier 50).
- [strategy_mutation][fragile][high]: Current signal uses 60-day windows for volatility/CS. Given the 15.1-day decay horizon, test shorter windows (20-40 days) for abnormal_vol and CS_spread.

## Concrete changes from the parent
1. **Increased signal smoothing by extending the DECAYLINEAR window from 80 to 130 bars.** — Extending the decay window directly reduces annual signal turnover, lowering the turnover regularizer and allowing the factor to prioritize higher-persistence alpha over short-term noise.
2. **Lowered the hyperbolic tangent multiplier in the market regime filter from 50 to 15.** — A lower multiplier softens the regime transition, preventing binary, high-churn regime flips and allowing for smoother, more stable factor exposure during periods of shifting market volatility.
3. **Reduced the lookback window for Corwin-Schultz spread and abnormal volume from 60 to 40 bars.** — Shortening these windows aligns the microstructure signal speed more closely with the observed 15-day decay horizon, ensuring the signal reacts more promptly to relevant microstructure anomalies before they dissipate.

