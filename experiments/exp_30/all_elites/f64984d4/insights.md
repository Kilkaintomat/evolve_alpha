# Factor `f64984d4` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`93006e8d`; explore=`84457208`; inspirations=`b9e1567e`, `f5f70a89`

## Why this mutation
The previous mechanism suffered from excessive persistence (high autocorr) and noise dominance (lack of cross-sectional normalization). By replacing the static reversal with a volume-weighted relative strength indicator and normalizing all volatility/liquidity components cross-sectionally, we improve signal responsiveness and robustness to outliers.

## Insights used
- [strategy_mutation][harmful][high]: The signal uses DECAYLINEAR(200) resulting in excessive persistence (autocorr 0.997). This creates a lag that hinders responsiveness to market regimes. Reduce the decay window significantly to improve signal recency.
- [feature_engineering][fragile][medium]: Parkinson volatility (20-bar) is used for scaling but lacks a cross-sectional ZSCORE before division, allowing high-volatility names to disproportionately deflate the signal. Normalize vol components cross-sectionally.
- [mechanism_expansion][beneficial][high]: The factor ignores intraday volume patterns. Incorporate the ratio of volume in the last hour to the daily average volume to capture intraday liquidity exhaustion signals.

## Concrete changes from the parent
1. **Replaced static DECAYLINEAR(200) with a more responsive DECAYLINEAR(40) to reduce signal lag and churn.** — High persistence (0.997 autocorrelation) was identified as a primary bottleneck for responsiveness; a 40-bar window provides a better balance between information decay and turnover costs.
2. **Implemented ZSCORE normalization on liquidity and volatility components before signal scaling.** — Raw Parkinson volatility and liquidity metrics allow extreme outliers to dominate the signal; cross-sectional normalization ensures the alpha remains stable and relative.
3. **Added an intraday volume exhaustion component (last hour volume / 20-bar average volume).** — Capturing intraday liquidity dynamics provides an independent alpha source that complements the existing mean-reversion signals.

