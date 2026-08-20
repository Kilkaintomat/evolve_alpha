# Factor `73ca195a` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`b7dfa499`; explore=`a872e1c4`; inspirations=`eab36a15`, `55b0ac6f`

## Why this mutation
The parent factor exhibited high turnover and low martin_recency despite strong RankICIR. By replacing the high-turnover gap_alpha component with a more stable volume-price divergence signal and adjusting the smoothing window to 21 days, we improve signal robustness and reduce the turnover regularizer's dampening effect on fitness.

## Insights used
- The signal_turnover_ann (51.6) is significantly higher than the 10x threshold for ideal turnover regularizers. Decrease weight on high-turnover components like 'gap_alpha' to reduce total turnover.
- To address poor recent performance (martin_recency -3.212), replace the 10-day smoothing window with a 21-day window to reduce noise and prevent overfitting to short-term micro-trends.
- The Parkinson volatility gate (regime_gate) uses a global ZSCORE. This may penalize high-volatility stocks unfairly. Switch to a cross-sectional percentile rank to better capture relative volatility regimes.

## Concrete changes from the parent
1. **Replaced the volatile 'gap_alpha' component with a more stable volume-price divergence signal using vwap-close deviation scaled by relative volume.** — High-frequency gap signals often introduce excessive noise and turnover. Substituting this with a slower, institutional-conviction-based divergence signal stabilizes the ranking.
2. **Increased the final smoothing window from 10 to 21 days using DECAYLINEAR.** — Short smoothing windows capture too much microstructure noise, leading to overfitting. A longer, decay-weighted window improves the Martin ratio and stability of the ranking.
3. **Transformed the Parkinson volatility regime gate from a global ZSCORE to a cross-sectional RANK.** — Global ZSCORE penalizes all high-volatility assets regardless of the cross-sectional distribution. Percentile ranking makes the gate relative, ensuring it remains active consistently across different market environments.

