# Factor `d44a90dd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`95613b3f`; explore=`73ecfa1e`; inspirations=`3c92e39f`, `fc20d929`

## Why this mutation
This mutation targets the observed noise and high-turnover issues by replacing the linear return cross-product with a path-quality filtered, volatility-adjusted non-linear interaction. By introducing Parkinson-range volatility and RSQUARE_T trend filtering, the mechanism gains structural robustness to varying market regimes while keeping the beta-neutral book performant.

## Insights used
- The factor utilizes a cross-product of overnight/intraday returns and volume conviction. The low RankIC (0.0005) suggests the current interaction is noisy. Shift towards non-linear volume interactions.
- Factor autocorrelation (0.911) is high, nearing the slow-churn limit. The DECAYLINEAR(20) smoothing keeps it stable but limits responsiveness. Reduce window to 10 to increase alpha capture frequency.
- The current alpha lacks path-quality features. Introduce a trend-strength component (e.g., RSQUARE_T of price against time) to filter out regime-less periods that dilute IC.

## Concrete changes from the parent
1. **Integrated an R-squared based path-quality filter to weight the signal by trend reliability.** — Adding RSQUARE_T ensures the signal identifies strong, persistent trends rather than noisy price movements, which should improve the RankIC by isolating regime-rich periods.
2. **Replaced return-based standard deviation with Parkinson-range (high/low) volatility for regime detection.** — Parkinson volatility is more efficient at capturing intraday price range dynamics, offering a more stable denominator for volatility-adjusted alpha construction.
3. **Reduced decay window for signal smoothing (DECAYLINEAR 20 -> 10).** — Shortening the smoothing window increases the signal's responsiveness to fresh information, helping to lower the high autocorrelation while capturing alpha faster.

