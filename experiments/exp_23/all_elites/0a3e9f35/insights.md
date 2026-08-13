# Factor `0a3e9f35` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`286ad8c7`; explore=`f5cc5e9f`; inspirations=`d934d2dc`, `6b06d350`

## Why this mutation
The current strategy suffers from excessive turnover and high style clustering. I introduce a regime-dependent gating mechanism based on rolling volatility and replace hard scalar offsets with rank-based normalization to stabilize cross-sectional output and reduce churn.

## Insights used
- High signal_turnover_ann (162.1) significantly penalizes fitness. Factor_autocorr_raw (0.59) indicates high churn. Mutation should increase DECAYLINEAR windows or incorporate low-pass filters to stabilize the ranking.
- Amihud_shock division is high-impact. Replace with a ZSCORE/RANK transformation to prevent extreme value outliers from dominating the cross-section.
- The 20-day lead_lag REGBETA window is short and noisy. Increasing to 60-120 days may improve signal-to-noise ratio and stabilize the contribution to the raw_signal.

## Concrete changes from the parent
1. **Replaced fixed scalar offsets in liquidity normalization with cross-sectional RANK-based scaling.** — Fixed offsets (like 0.5) behave inconsistently when volatility spikes; rank-based scaling ensures the factor is robust to outliers, reducing signal noise and turnover.
2. **Increased the lead-lag estimation window from 20 to 60 days.** — The shorter 20-day window was capturing transient noise as structural alpha; a 60-day window provides a more reliable signal of systematic lead-lag behavior.
3. **Added a regime-filter gating signal based on 60-day rolling volatility trend.** — Applying a low-pass filter to the signal strength based on market regimes reduces churn during high-volatility periods, improving the Martin recency and fitness consistency.

