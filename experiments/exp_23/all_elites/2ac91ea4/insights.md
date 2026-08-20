# Factor `2ac91ea4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f2d19a4d`; explore=`107474c9`; inspirations=`d01b05a3`, `7e5e033c`

## Why this mutation
This evolution integrates a more robust cross-sectional volatility normalization (using Parkinson-range volatility term structure) with a smoother, macro-aware trend signal that replaces the binary Brent-tilt. By combining these structural refinements with an EMA-based signal smoothing, we expect to simultaneously improve the RankIC decay horizon and reduce the signal churn that penalized the previous generation.

## Insights used
- The Parkinson volatility term structure filter is effective but currently applied as a scaling factor. Consider incorporating it as a cross-sectional rank-normalizer to handle vol-regime shifts more robustly.
- The macro_weight based on Brent trends is binary and noisy. Replace simple thresholding with continuous scaling using TS_MEAN or EMA of Brent returns to smooth the regime-switch impact.
- Factor signal turnover (37.9) is too high, leading to significant fitness penalty. Incorporate EMA smoothing on the final raw_signal to improve rank autocorrelation and reduce churn.

## Concrete changes from the parent
1. **Replaced binary macro-tilts with continuous EMA-smoothed trend indicators; specifically substituted the binary Brent-trend (brent > 0) with a normalized EMA-based z-score of Brent returns.** — Binary filters create sharp regime-switch noise that increases turnover; continuous scaling provides a more nuanced exposure to macro trends while reducing signal variance.
2. **Integrated a cross-sectional volatility term-structure normalizer; implemented as the ratio of short-to-long term Parkinson volatility (EMA20/EMA120) for rank-adjustment.** — Normalizing by volatility term-structure accounts for sudden regime shifts in intraday price ranges, which helps prioritize stocks with stable risk profiles.
3. **Standardized signal smoothing via short-term EMA; applied an EMA(5) to the final composite signal before the final cross-sectional rank.** — Applying a light EMA smoothing layer reduces signal chatter and improves the daily rank autocorrelation, which directly reduces the turnover cost penalty.

