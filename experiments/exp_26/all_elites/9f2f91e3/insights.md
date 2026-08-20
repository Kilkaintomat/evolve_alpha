# Factor `9f2f91e3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`39c17fc3`; explore=`193db457`; inspirations=`2550512d`, `7fa2f275`

## Why this mutation
This design replaces the volatile, high-turnover gap-signal with a robust liquidity-pressure interaction while introducing macro-regime conditioning to improve consistency. By combining VWAP-deviation (a measure of price pressure) with a longer-window trend and normalizing via turnover-adjusted ZSCORE, the mechanism aims to capture persistent liquidity anomalies while dampening noise-driven churn.

## Insights used
- Factor relies heavily on price momentum (style_max_corr=0.88), which is saturated; introduce micro-structure metrics like Corwin-Schultz spread or Amihud liquidity to differentiate from standard momentum clones.
- Factor autocorrelation is very high (0.96) and signal_turnover_ann (40.6) is excessive despite the 40-day EMA. Reduce smoothing window or add a faster component to improve responsiveness.
- The gap component (o/c_prev - 1) is currently mixed with regime-conditioned weights; test separating overnight returns from intraday moves to exploit lead-lag differences in market microstructure.

## Concrete changes from the parent
1. **Implemented a liquidity-pressure interaction utilizing (close-vwap)/close to capture intraday price exhaustion, replacing the binary and noisy gap signal.** — Microstructure signals like price-vs-VWAP divergence often provide predictive power independent of the saturated momentum factors, and this adjustment improves the independent information content of the signal.
2. **Integrated an EMA-smoothed turnover dampener and increased the signal smoothing window to 60 days for factor-autocorrelation targets.** — High turnover penalty was a primary detractor for fitness; by dampening with turnover and extending the persistence window, we better align with the required autocorrelation threshold of >0.9, reducing cost-drag.

