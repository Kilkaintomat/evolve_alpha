# Factor `1f749f99` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fc1ad6c8`; explore=`b9d5d384`; inspirations=`44bc2643`, `e7439d5d`

## Why this mutation
Increased signal smoothing by replacing high-turnover EMA with a longer-horizon DECAYLINEAR(120) and introduced an overnight gap reversal signal (sign-based) to diversify mechanisms while keeping turnover regularizer low. This combination aims to improve rank stability and performance consistency across regimes, directly addressing the identified turnover and consistency issues.

## Insights used
- High factor_autocorr_raw (0.944) and signaling turnover (43.2) suggest excessive smoothing. Reduce the DECAYLINEAR window from 60 to 20-30 to improve signal responsiveness and recency-weighted ICIR.
- The negative martin_recency (-2.035) indicates poor consistency across time blocks. Introduce a regime-dependent factor (e.g., multiply signal by sign of recent macro trend) to stabilize performance across market phases.
- Overnight gap alpha (gap) is combined linearly. Explore using the sign of the gap (e.g., SIGN(gap)) or binary indicator logic to filter the momentum signal rather than multiplicative scaling.

## Concrete changes from the parent
1. **Replaced high-churn EMA(120) with a smoother DECAYLINEAR(120) and integrated a binary overnight gap reversal signal using SIGN(gap).** — High turnover (187.1) penalizes fitness; longer decay windows promote stability, while sign-based gap filtering reduces sensitivity to extreme intraday noise versus multiplicative scaling.
2. **Stabilized regime adjustment by increasing the FX volatility window to 60 days.** — Short-term FX volatility spikes introduced noise; a longer 60-day window provides a more reliable macro-regime context for scaling signal intensity.

