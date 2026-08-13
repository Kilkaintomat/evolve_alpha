# Factor `6af477ee` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cb562678`; explore=`445c179b`; inspirations=`5c9da624`, `1437b029`

## Why this mutation
I am replacing the high-turnover binary regime and short-term smoothing with a more robust, liquidity-aware signal structure. By incorporating an Amihud-based liquidity shock and a continuous trend-following mechanism, I aim to stabilize the ranking and reduce the excessive turnover regularizer penalty observed in the parent.

## Insights used
- The signal turnover is high (63.4) relative to the sluggish rank autocorrelation (0.948), leading to a heavy fitness penalty. Introduce a stronger smoothing mechanism or lower-frequency indicators to reduce turnover.
- The liquidity interaction (vol_conc * rev_signal) is strong but static. Incorporate a cross-sectional Z-score of Amihud liquidity (ILLIQ) to improve the signal's information efficiency.
- The signal uses a simple RANK of decay-linear outputs. Replace with a non-linear activation (e.g., SIGNEDPOWER) to amplify the tails of the cross-sectional ranking.

## Concrete changes from the parent
1. **Replaced binary regime switching with a continuous tanh-based trend signal and smoothed the risk dampener window.** — Binary regimes create sharp, disruptive shifts in the factor weighting. A continuous tanh mapping allows for gradual adjustment as the USDRUB trend evolves, improving stability and reducing turnover.
2. **Integrated a Z-scored Amihud liquidity shock component alongside the momentum trend.** — Amihud liquidity shocks capture price impact pressure. By Z-scoring this component, it becomes cross-sectionally robust and directly addresses the 'liquidity trap' insights, moving away from simple volume-based concavity.
3. **Replaced simple RANK with a SIGNEDPOWER(..., 2.0) non-linear transformation before the final ranking.** — Signed power amplification isolates the extreme tail behavior of the signals, which is where the strongest alpha resides, rather than blindly ranking the entire cross-section.

