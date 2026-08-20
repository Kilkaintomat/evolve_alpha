# Factor `e97b98d6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a3f841dd`; explore=`96e27158`; inspirations=`41b3d73e`, `7d41701b`

## Why this mutation
Acting on the harmful high signal turnover, I introduced non-linear scaling of volatility and curtailed ZSCORE to prevent outlier noise from driving the signal. This approach preserves the successful structural anomalies found in the parent while adding robust regime-aware filtering.

## Insights used
- [strategy_mutation][beneficial][high]: The factor has high autocorrelation (0.948) and turnover (60.4). The 5-day decay is too slow. Replace DECAYLINEAR(..., 5) with a faster 2 or 3-day window to reduce turnover and increase responsiveness.
- [threshold_tuning][fragile][low]: The ZSCORE prior to RANK(DECAYLINEAR) effectively normalizes cross-sectional distribution but may discard meaningful tail information. Experiment with capping the ZSCORE at +/- 3 before ranking to maintain tail sensitivity.

## Concrete changes from the parent
1. **Implemented non-linear scaling of the final signal using a 3-day decay window and capped ZSCORE values.** — Reducing the decay window to 3 bars improves signal responsiveness. Capping the ZSCORE at +/- 3 retains outlier sensitivity while preventing extreme price gaps from dominating the cross-sectional ranking, which addresses the high-churn observed.
2. **Added a non-linear interaction term by squaring the liquidity-adjusted trend component.** — By introducing non-linear interaction terms, the factor can better capture the threshold dependencies between liquidity shocks and trend momentum, which often exhibit non-linear decay patterns.

