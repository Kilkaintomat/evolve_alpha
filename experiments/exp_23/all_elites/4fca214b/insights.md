# Factor `4fca214b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`90d0f314`; explore=`cf3d1828`; inspirations=`e788db0b`, `c34d2b0e`

## Why this mutation
The current factor suffers from excessive signal turnover and high style correlation. By replacing raw price components with VWAP-normalized intraday intensity and introducing a macro-regime gate based on USDRUB trends, I aim to preserve the edge while reducing noise and improving regime sensitivity.

## Insights used
- [turnover_reduction][beneficial][high]
- [mechanism_diversification][beneficial][high]
- [policy_bias_optimization][fragile][medium]

## Concrete changes from the parent
1. **Normalized the intraday intensity component against VWAP instead of raw high/low range to capture execution anomalies.** — VWAP provides a more stable baseline for price-volume flow than daily high/low range, reducing noise in the intraday intensity signal and improving signal quality.
2. **Introduced a macro-regime gate scaling the total factor by the 20-day trend of USDRUB.** — Conditioning the factor on the macro environment adapts the signal to different volatility regimes, which helps in reducing inconsistent performance and improving the recency-weighted Martin ratio.
3. **Increased the DECAYLINEAR smoothing window to 60 days.** — Lengthening the smoothing window reduces the turnover regularizer penalty by lowering factor lag and raw signal churn, boosting overall fitness.

