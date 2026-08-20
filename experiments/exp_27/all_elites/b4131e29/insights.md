# Factor `b4131e29` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0d26eac4`; explore=`5dc1c0dc`; inspirations=`534749b9`, `9da0a560`

## Why this mutation
I am addressing the high turnover and signal decay issues by reducing the DECAYLINEAR window to a more responsive 30-bar setting and introducing a high-frequency overnight gap component to capture microstructure anomalies. This balanced approach preserves the proven residual and vwap-pressure mechanisms while increasing the signal responsiveness to improve the decaying RankIC.

## Insights used
- The signal is too stable (autocorr 0.997), leading to high ic_decay_horizon (39.7). Reduce DECAYLINEAR window from 90 to 20-30 to increase signal responsiveness and improve rank_icir.
- Signal turnover is 20.5, double the threshold for optimal turnover regularizer efficiency. Current DECAYLINEAR(120) is too slow to react while still churning too much.
- Factor uses price-volume divergence (vwap_pressure) and residuals. Introduce 'overnight vs intraday' gap returns to capture microstructure anomalies distinct from the current reversal-heavy logic.

## Concrete changes from the parent
1. **Reduced signal decay window from 120 to 30 bars to increase responsiveness.** — Signal turnover was excessively high relative to the target threshold; a shorter decay window improves RankICIR by allowing the signal to update more frequently, which is vital for maintaining edge in short-term microstructure.
2. **Added overnight gap return component integrated into the composite alpha.** — The overnight gap provides distinct information about intraday mean reversion potential compared to end-of-day price-volume divergence, diversifying the alpha sources and reducing reliance solely on reversal.
3. **Standardized components using ZSCORE before additive combination.** — Ensures that alpha components (residual, vwap pressure, and gap) contribute equally to the ranking, preventing high-variance components from dominating the cross-section.

