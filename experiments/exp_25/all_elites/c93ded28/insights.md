# Factor `c93ded28` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d4f9eaa`; explore=`694a0d98`; inspirations=`cff97a67`, `c9dfddf7`

## Why this mutation
I integrated a macro-conditioned slope and a microstructure-based relative volume metric to differentiate the signal from standard momentum. By increasing the smoothing window and using rank-based inverse volatility, I reduced the signal turnover and stabilized the factor during high-volatility regimes.

## Insights used
- The signal turnover (118.3) is too high for the regularizer, hurting fitness. Increase EMA window (e.g., to 20 or 40) to force slower, more stable long-term factor positioning.
- Replace it with a smoothed relative volume metric: (vol/TS_MEAN(vol, 20)) to maintain signal intent while reducing daily volatility.
- The factor ignores macro context. Integrate USDRUB or Brent trends as a multiplier for the 'pressure' component to improve performance during regime shifts.

## Concrete changes from the parent
1. **Integrated macro-conditioned trend multiplier and replaced volume exhaustion with a smoothed relative volume metric.** — Adding USDRUB trend slope creates a regime-aware adaptive component, while the smoothed relative volume metric maintains signal intent without the extreme churn inherent in the previous exhaustion logic.
2. **Increased EMA window to 60 bars and implemented rank-based inverse volatility scaling.** — Lengthening the smoothing window forces longer-term positioning, lowering turnover costs (regularizer), while rank-based volatility adjustment prevents the factor from being overwhelmed by outliers.

