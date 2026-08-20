# Factor `74d25d46` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b93973d2`; explore=`d86b3c46`; inspirations=`1701fb4e`, `24f691f5`

## Why this mutation
The model preserves the momentum-reversal-volume core but introduces a new intraday gap mechanism and adjusts volatility scaling. By using a decay-based smoothing (DECAYLINEAR) instead of EMA, we aim to better balance signal freshness with the turnover costs identified as a major friction point in the parent lineage.

## Insights used
- Incorporating intraday gap behavior (open-to-close vs close-to-open) as a new mechanism.
- High factor_autocorr_raw (0.947) and signal_turnover_ann (53.7) imply excessive churning. Reduce EMA window or use DECAYLINEAR for smoother rank transitions to lower turnover costs.
- Parkinson range vol_scale in the denominator is currently fixed-roll (20). Consider using a faster or adaptive decay for volatility to better penalize erratic signals in high-vol regime shifts.

## Concrete changes from the parent
1. **Introduced an intraday gap alpha component based on the difference between the open price and the previous close, normalized.** — Intraday gaps capture overnight information diffusion, which is a structural anomaly distinct from daily price momentum, potentially improving alpha diversity and signal decay characteristics.
2. **Replaced EMA smoothing with a decay-linear filter and adapted volatility scaling.** — DECAYLINEAR reduces signal noise and churn compared to simple EMA, helping to address the high turnover identified in lineage stats while maintaining signal relevance.

