# Factor `fa32d149` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`90e4a5c8`; explore=`487ad80f`; inspirations=`54f60948`, `f0623c6c`

## Why this mutation
I am replacing the regime-dependent USDRUB macro-multiplier with a behavioral price-to-high distance anomaly to improve style independence. Simultaneously, I am reducing the DECAYLINEAR period to increase sensitivity to new information, addressing the high autocorrelation and improving recency-weighted metrics.

## Insights used
- Factor autocorrelation is 0.99, indicating extreme inertia. While it reduces turnover costs, it masks signal decay. Mutation should reduce the DECAYLINEAR period to increase sensitivity to new information.
- Introduce a new mechanism: relative price-to-high distance (1 - close/rolling_max). This captures behavioral 'anchoring' effects distinct from pure momentum or liquidity spreads, lowering style correlation.

## Concrete changes from the parent
1. **Replaced the macro-regime USDRUB multiplier with an anchoring-based price-to-high distance feature.** — The USDRUB filter introduced regime-dependency and instability; the price-to-high distance (1 - close/rolling_max, 20d) captures a behavioral market anomaly that is structurally more persistent and independent of external macro shocks.
2. **Reduced the DECAYLINEAR smoothing window from 30/20 to 12 bars.** — Higher autocorrelation (0.99) suggests the signal is too sluggish; a shorter decay window improves responsiveness to rapid alpha shifts and helps decouple the factor from stale momentum.

