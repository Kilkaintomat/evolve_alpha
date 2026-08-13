# Factor `e89144fa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`518b9a42`; explore=`22030d66`; inspirations=`e76ae531`, `95b02dd8`

## Why this mutation
This model integrates price-volume VWAP pressure and trend quality metrics into a robust mechanism. It replaces volatile volume-ratio logic with liquidity-scaled price performance to improve RankICIR stability and reduce signal churn.

## Insights used
- The factor relies on raw volume ratios (VR), which correlates highly (0.85) with established style anchors.
- Current signal turnover (59.0) is unnecessarily high compared to the 0.948 rank autocorrelation, causing a 0.148 turnover penalty.
- The VR metric is sensitive to extreme volume days. Introduce a rank-based normalization or cap volume by its own 60-day median to suppress outliers and improve RankICIR stability.

## Concrete changes from the parent
1. **Implemented VWAP-relative price pressure scaled by liquidity to replace raw volume ratios.** — VWAP-relative price captures microstructure pressure more robustly than simple volume ratios, reducing style correlation and providing a cleaner signal for trend identification.
2. **Transitioned from simple windowed sums to DECAYLINEAR smoothing for the final factor.** — Smoothing via DECAYLINEAR reduces signal noise and rank-based churn compared to TS_SUM, lowering turnover costs and improving the turnover regularizer.
3. **Added a 60-day median turnover cap for volume metrics.** — Capping volume by the 60-day median reduces sensitivity to outlier volume days, ensuring the mechanism respects genuine liquidity constraints.

