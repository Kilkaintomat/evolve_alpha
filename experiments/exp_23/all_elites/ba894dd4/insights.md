# Factor `ba894dd4` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f39c5d53`; explore=`123b7703`; inspirations=`5442f4cd`, `fc6242a1`

## Why this mutation
The signal historically suffers from high turnover (94.7) and inconsistent performance across regimes (martin_recency -4.032). By extending the main smoothing EMA from 5 to 21 bars, I will reduce turnover and align the signal with the 16.3-bar decay horizon, while replacing the ZSCORE-based regime gate with a more robust percentile-rank approach to improve stability.

## Insights used
- High signal turnover (94.7) severely impacts fitness via turnover_reg. The EMA(5) is insufficiently smoothing. Increase EMA window to 20-60 to reduce churn and align with the 16.3-bar decay horizon.
- The negative martin_recency (-4.032) suggests poor consistency across time regimes. The regime_gate uses ZSCORE, which is sensitive to outliers. Replace ZSCORE with a rolling percentile rank to stabilize the gate.

## Concrete changes from the parent
1. **Increased the final signal smoothing EMA window from 5 to 21 bars.** — Reducing signal churn is critical for fitness because the turnover penalty currently consumes ~0.24 of the score. An EMA window of 21 bars (~1 month) aligns the signal reaction speed with the measured 16.3-bar information decay horizon.
2. **Replaced ZSCORE-based regime gating with a rolling percentile rank transform.** — ZSCORE is highly sensitive to extreme volatility spikes (outliers), which often leads to erratic signal behavior during stressful market phases. A percentile rank (0-1) is naturally bounded and distribution-invariant, providing a smoother and more robust attenuation of the signal in high-volatility regimes.

