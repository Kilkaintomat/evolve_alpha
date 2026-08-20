# Factor `6e605062` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41af55b2`; explore=`5246652a`; inspirations=`2d91b5c2`, `28b9b256`

## Why this mutation
I integrated a liquidity-aware microstructure signal with a responsive, regime-gated momentum core to balance performance and turnover. By applying non-linear scaling to volatility and leveraging a dual-window trend mechanism, I aim to improve the Martin ratio and enhance signal recency as suggested by the performance metrics.

## Insights used
- High factor_autocorr_raw (0.977) and signal_turnover_ann (39.1) indicate excessive smoothing.
- The Martin_recency (-2.924) is poor, suggesting the factor performance is unstable across time regimes.
- Introduce a conditioning on the overnight gap vs. the prior 60-day range.

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 20 to 8 bars and implemented non-linear volatility scaling using ZSCORE of Parkinson range.** — Reducing smoothing improves signal recency and responsiveness; ZSCORE scaling ensures adaptive volatility gating that filters noise better than rank-based thresholds.
2. **Added a regime-adaptive overnight gap filter scaled by the 60-day range.** — Conditioning the overnight signal reduces noise by ensuring the gap is significant relative to recent price behavior, directly addressing the Martin ratio instability.

