# Factor `724560fb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7fa2f275`; explore=`4660afb2`; inspirations=`39c17fc3`, `0a562f67`

## Why this mutation
This model addresses high style correlation and signal decay by shifting from a simple volume-weighted price ratio to a more robust, liquidity-adjusted microstructure signal. By combining the Corwin-Schultz spread proxy with an abnormal turnover component, we create a factor that specifically captures liquidity friction risks rather than pure momentum, while using EMA smoothing to ensure consistency and lower turnover.

## Insights used
- The current Volume Price Trend mechanism is highly style-correlated (0.85). Shift focus to liquidity-based anomalies like Amihud Illiquidity or Corwin-Schultz spread to reduce style crowding.
- Factor autocorrelation is 0.948, indicating very slow turnover. While this avoids costs, the signal decay is high (39 bars). Use DECAYLINEAR to smooth signals rather than raw 26-bar TS_SUM.
- Low martin_recency (-3.878) suggests inconsistent returns. Normalize the factor using ZSCORE per bar to ensure consistent ranking distributions over time, preventing outlier dominance in performance.

## Concrete changes from the parent
1. **Integrated a liquidity-adjusted microstructure spread mechanism.** — Replaced the simple volume-price trend with a liquidity-friction model using the Corwin-Schultz spread proxy (High/Low ratio) scaled by relative turnover. This diversifies the signal source away from pure momentum and toward microstructure risk.
2. **Replaced raw summation with smoothed EWMA decay.** — Using DECAYLINEAR and EMA instead of TS_SUM reduces signal noise and improves the signal decay profile, directly addressing the high autocorrelation and slow decay issues identified in the parent.

