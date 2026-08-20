# Factor `196e217c` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`2f1c28af`; explore=`d4c3c87e`; inspirations=`f0519a21`, `eee5b6de`

## Why this mutation
I am refining the signal to prioritize liquidity-driven anomalies by incorporating volume-to-shares-outstanding normalization and shifting to a more robust VWAP-relative pricing mechanism. The smoothing window has been adjusted to 60 days to balance signal responsiveness with the turnover penalty, specifically aiming to reduce the annual turnover while maintaining sufficient information decay.

## Insights used
- Turnover (146.3) is excessive, penalizing fitness by 0.366. The 30-bar SMA is insufficient for stability. Increase SMA window to 60-90 days to prioritize low-churn signals.
- The signal currently uses daily raw turnover (v). Use volume/shares_outstanding (turnover) to normalize for company size across the cross-section, ensuring liquidity consistency.
- The current price-volume interaction (H+L/2 - shift(H+L/2)) / volume is noisy. Replace with VWAP-relative pricing (Close/VWAP - 1) to capture liquidity-driven return drift more robustly.

## Concrete changes from the parent
1. **Replaced high-noise price-volume interaction with liquidity-adjusted VWAP-relative pricing; specifically used `(close / vwap - 1) * turnover`.** — VWAP-relative pricing is a standard robust proxy for short-term liquidity distortions. Multiplying by `turnover` (volume / shares outstanding) ensures the signal is normalized by market capitalization, preventing larger/smaller cap stocks from disproportionately dominating the cross-section.
2. **Increased signal smoothing window from 30 to 60 days; specifically moved from `SMA_CN(raw, 30, 2)` to `EMA(raw, 60)`.** — Expanding the smoothing window directly combats the high turnover penalty identified in the lineage. By using an EMA, we maintain recency-weighting while significantly lowering the rank autocorrelation, which aligns the turnover profile with the fitness-maximizing structure.

