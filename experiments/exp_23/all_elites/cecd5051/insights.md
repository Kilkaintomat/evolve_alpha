# Factor `cecd5051` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bd6c82fe`; explore=`e6364f23`; inspirations=`daebda2b`, `4613c4ce`

## Why this mutation
To address the extreme autocorrelation and poor recency performance, I am replacing the rigid 60-day trend-following component (ARGMAX) with a volatility-weighted divergence measure and shortening the beta estimation window to capture more current idiosyncratic residuals. This combination of structural diversification and increased responsiveness should improve recent regime robustness while maintaining the beneficial low-turnover mechanism.

## Insights used
- strategy_mutation
- threshold_tuning
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced the 60-day ARGMAX trend component with a volatility-adjusted intraday price divergence signal.** — The ARGMAX trend bias was crowding the alpha space and creating rigid positioning; switching to a local divergence measure based on (close - vwap) / (high - low) introduces a microstructure-aware signal that is more responsive to short-term anomalies.
2. **Shortened the beta estimation window for residualization from 250 days to 60 days.** — A 250-day window is too slow for rapidly changing market betas; moving to a 60-day window allows the residualization process to adapt to current volatility regimes and more effectively isolate idiosyncratic alpha.
3. **Introduced a non-linear decay scheme by replacing the static 20-day DECAYLINEAR with a smaller 12-day window.** — Reducing the smoothing horizon increases the factor's sensitivity to recent market information, which is critical for correcting the poor Martin recency observed in the parent factor.

