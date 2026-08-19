# Factor `2a751858` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`84457208`; explore=`a2c789b9`; inspirations=`b9e1567e`, `81d3295f`

## Why this mutation
The existing factor suffers from excessive churn and ineffective signal combinations; I introduced a robust volume-weighted liquidity flow mechanism and applied component-level volatility scaling to prevent outlier dominance. This approach preserves the core residualized return logic while replacing the brittle additive structure with a normalized, liquidity-aware architecture.

## Insights used
- The signal uses DECAYLINEAR(200) resulting in excessive persistence (autocorr 0.997). This creates a lag that hinders responsiveness to market regimes. Reduce the decay window significantly to improve signal recency.
- The factor ignores intraday volume patterns. Incorporate the ratio of volume in the last hour to the daily average volume to capture intraday liquidity exhaustion signals.
- Parkinson volatility (20-bar) is used for scaling but lacks a cross-sectional ZSCORE before division, allowing high-volatility names to disproportionately deflate the signal. Normalize vol components cross-sectionally.

## Concrete changes from the parent
1. **Replaced the brittle additive signal structure with a multiplicative volume-liquidity normalized pipeline.** — The additive sum of disparate microstructure signals (gap, pressure, residual) often leads to noise cancellation; normalizing components by their cross-sectional Z-scores before aggregation ensures each signal contributes consistently to the final ranking.
2. **Integrated an intraday liquidity exhaustion signal using the ratio of current-hour volume to daily median volume.** — Intraday volume surges often precede mean-reversion; explicitly capturing this flow information allows the model to differentiate between liquidity-driven noise and fundamental trend exhaustion.
3. **Reduced the smoothing window and introduced cross-sectional normalization for volatility scaling.** — Decreasing the decay window improves signal recency (addressing the autocorrelation issue), and Z-scoring the Parkinson volatility before division prevents high-volatility assets from consistently suppressing the alpha across the whole cross-section.

