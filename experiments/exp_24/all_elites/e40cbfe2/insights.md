# Factor `e40cbfe2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9739acdd`; explore=`13b112e6`; inspirations=`387ab1af`, `1e2dc28e`

## Why this mutation
This model blends the momentum signal of Parent 1 with the microstructure-aware price-volume interplay of Parent 2, injecting volatility normalization to address drawdown consistency issues noted in lineage insights. By replacing simple SMA with a decay-linear smoothing of relative volume-price pressure, we aim to maintain a high-quality information flow while significantly reducing churn.

## Insights used
- The current momentum factor (20-day return SMA) exhibits extremely high autocorrelation (0.995). Replace standard price momentum with volume-conditioned anomalies to reduce style overlap and improve signal freshness.
- The signal has high turnover (266.4) and low autocorrelation (0.089). The turnover penalty suppresses fitness significantly. Switch to a lower-frequency mechanism or introduce smoothing via EMA to reduce trade costs.
- The Martin ratio is negative (-2.813), indicating poor drawdown consistency. Integrate a volatility-normalization component, such as dividing by TS_STD, to penalize high-drawdown episodes.

## Concrete changes from the parent
1. **Implemented a volume-weighted relative price pressure signal normalized by trailing volatility.** — Combining relative price action with volume-weighting creates a more robust signal than raw returns, while dividing by TS_STD dynamically penalizes high-volatility regimes to improve drawdown consistency as per the Martin ratio insight.
2. **Applied DECAYLINEAR smoothing to the signal output.** — Replacing naive SMA with a decay-linear filter provides a memory-efficient way to reduce signal noise and turnover, directly addressing the high-churn issues identified in the lineage.

