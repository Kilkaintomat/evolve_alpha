# Factor `17887d47` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fc1ad6c8`; explore=`b9d5d384`; inspirations=`44bc2643`, `0b4d1f2d`

## Why this mutation
The current factor suffers from high turnover and poor regime consistency, leading to low recency-weighted metrics. By replacing simple momentum with a volatility-normalized, decay-weighted mechanism and incorporating an overnight gap signal (the 'overnight vs intraday' decomposition), we aim to broaden the alpha source and improve signal stability.

## Insights used
- High factor_autocorr_raw (0.944) and signaling turnover (43.2) suggest excessive smoothing.
- The negative martin_recency (-2.035) indicates poor consistency across time blocks.
- Explore 'overnight vs intraday' decomposition.

## Concrete changes from the parent
1. **Replaced EMA(120) with a longer-horizon DECAYLINEAR(120) for momentum, and incorporated a binary overnight gap signal.** — Moving from EMA to DECAYLINEAR provides a more controlled decay of stale information, improving rank stability. Adding a gap component directly addresses the 'overnight vs intraday' decomposition insight, diversifying the alpha beyond simple residual momentum.
2. **Implemented a regime-adaptive filter using a 60-day FX volatility window to scale the signal strength.** — Short-term FX volatility filters proved too nervous; extending the window to 60 days provides a more robust estimate of macro regime stability, helping to smooth performance across heterogeneous time blocks.

