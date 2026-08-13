# Factor `644d0e6c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`435ad55b`; explore=`1c84d2e1`; inspirations=`b0bd85d0`, `1c9447fc`

## Why this mutation
The previous mechanism suffered from high turnover and sensitivity to microstructure noise. I replaced the noisy, high-turnover VWAP pressure signal with a more robust trend-following mechanism (TS_ARGMAX) and introduced a macro-regime tilt using USDRUB correlation to improve beta-neutrality and reduce style crowding.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [threshold_tuning]

## Concrete changes from the parent
1. **Replaced the noisy VWAP-based pressure signal with a trend-persistence signal (TS_ARGMAX).** — VWAP pressure is often transient and noisy, leading to high turnover. TS_ARGMAX on price measures trend persistence, which is a structural anomaly that tends to last longer, thus reducing signal churn.
2. **Introduced macro-regime conditioning via USDRUB price correlation.** — By incorporating a cross-sectional tilt based on USDRUB sensitivity, we inject macro-context that is independent of standard momentum styles, helping to diversify the alpha source.
3. **Increased EMA window length to 40 bars for signal stabilization.** — Expanding the smoothing window directly targets the high turnover observed in previous iterations (51.2 ann. turnover), shifting the factor toward a lower-frequency, higher-conviction regime.

