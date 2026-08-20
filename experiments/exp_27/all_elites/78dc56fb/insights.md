# Factor `78dc56fb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0d26eac4`; explore=`5dc1c0dc`; inspirations=`534749b9`, `9da0a560`

## Why this mutation
The signal was improved by introducing an 'overnight vs intraday' gap component to capture microstructure noise distinct from the main reversal logic, while concurrently reducing the DECAYLINEAR window to enhance responsiveness and improve rank_icir. Individual factor components are now ZSCORE-normalized before summation to ensure balanced cross-sectional influence, addressing the fragile scaling issue noted in recent lineage.

## Insights used
- The signal is too stable (autocorr 0.997), leading to high ic_decay_horizon (39.7). Reduce DECAYLINEAR window from 90 to 20-30 to increase signal responsiveness and improve rank_icir.
- The composite signal (flow + gap) * abnormal_vol / vol_adj mixes different scales. Normalize individual components (RANK or ZSCORE) before summation to prevent one term from dominating the cross-section.
- Factor uses price-volume divergence (vwap_pressure) and residuals. Introduce 'overnight vs intraday' gap returns to capture microstructure anomalies distinct from the current reversal-heavy logic.

## Concrete changes from the parent
1. **Shortened decay window and normalized component summation via ZSCORE.** — Reducing the DECAYLINEAR window from 90 to 30 increases signal responsiveness and lowers the high autocorrelation, while ZSCORE normalization prevents scale disparities from skewing the final cross-sectional rank.
2. **Added overnight-intraday gap decomposition as a microstructure anomaly.** — Capturing the overnight return separately from the intraday move allows for richer microstructure information extraction, distancing the alpha from purely trend-following or simple reversal mechanisms.

