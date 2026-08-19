# Factor `b2a59c7a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96233962`; explore=`24897946`; inspirations=`51d9f814`, `48bd08d9`

## Why this mutation
The factor incorporates a volume-weighted reversal mechanism and overnight/intraday decomposition to target microstructure anomalies while reducing style correlation. By using a decay-weighted filter with a balanced lookback, we aim to stabilize signal turnover and improve the persistence of the cross-sectional ranking.

## Insights used
- Current turnover (1030.8) is excessively high, destroying fitness (turnover_reg 2.577). The 20-bar window is too reactive. Increase smoothing or switch to a lower-frequency mechanism.
- Introduce an overnight-intraday decomposition. Compare (Open/Close) returns to standard close-to-close returns to capture gap-specific anomalies that are less crowded than price-quantile strategies.
- Introduce a volume-price interaction (e.g., VWAP-close divergence) to diversify the signal.

## Concrete changes from the parent
1. **Implemented a multi-component alpha combining overnight gaps, intraday reversal, and volume-weighted price pressure, smoothed with DECAYLINEAR(90).** — Combining distinct sources of alpha (gap and reversal) reduces reliance on a single price-quantile signal, while a longer decay window reduces churn to minimize the regularizer penalty.
2. **Added volume-weighted price pressure by using close/vwap divergence normalized by relative volume.** — VWAP-close divergence acts as a proxy for institutional trading pressure; weighting this by relative volume ensures the signal is most confident when turnover is significant, improving the signal-to-noise ratio.

