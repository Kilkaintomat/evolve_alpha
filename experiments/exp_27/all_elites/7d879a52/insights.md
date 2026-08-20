# Factor `7d879a52` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6914f749`; explore=`919ad5bf`; inspirations=`598c0f6a`, `99d3fc93`

## Why this mutation
I have replaced the high-churn linear trend R-squared with a robust microstructure anomaly combining Amihud liquidity risk and volatility-normalized overnight gaps. By incorporating a longer decay window and beta-residualization, the mechanism improves signal longevity and reduces turnover regularizer impact.

## Insights used
- The current linear trend R-squared (RSQUARE_T) produces slow, high-turnover signals (autocorr 0.96) causing high turnover penalties. Replace this momentum-proxy with a liquidity-based mechanism like Amihud ratio or Corwin-Schultz spread to reduce autocorrelation.
- Factor lacks predictive beta-residual power (rank_ic=0.008). Introduce a microstructure-based anomaly, such as the gap between VWAP and close price, to improve performance in the beta-neutral book.
- The 30-bar window for RSQUARE_T is likely suboptimal as it creates excessive signal churn. Shift to variable windows (e.g., 60 or 120 bars) or use a weighted moving average of the trend metric.

## Concrete changes from the parent
1. **Replaced momentum-based R-squared signal with an idiosyncratic liquidity-adjusted microstructure anomaly utilizing Amihud ratio and normalized overnight gaps.** — This addresses the high turnover and low beta-neutral predictive power of the parent, moving from a generic momentum proxy to a targeted structural anomaly.
2. **Introduced beta-neutralization via REGBETA and extended the temporal smoothing window to 60 bars.** — Extending the window reduces signal churn and turnover costs, while beta-residualization ensures the factor captures stock-specific skill rather than market beta, directly improving the fitness core.

