# Factor `a506dddf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2eb46201`; explore=`fb9f2fb9`; inspirations=`c282a884`, `761389d7`

## Why this mutation
The factor suffers from high turnover and poor consistency in Martin ratio. By introducing Amihud-based liquidity scaling and a shorter, more responsive smoothing window, we directly address the microstructure friction and decay horizon issues while maintaining the robust Parkinson volatility normalization.

## Insights used
- Factor is too slow (autocorr 0.988). DECAYLINEAR(126) forces extreme inertia, causing high drawdown (0.51). Reduce smoothing window to ~20-40 to capture faster regime shifts and improve Martin ratio.
- The current signal uses simple price-volume correlation (flow) and overnight gaps. The low RankIC (0.0084) suggests the signal lacks edge. Incorporate Amihud liquidity or Corwin-Schultz spread to better capture microstructure frictions.
- Parkinson volatility (20-day) is a strong volatility proxy. Increase responsiveness by adding a 5-day version to capture sudden spikes in intraday range, helping the model avoid turbulent regimes.

## Concrete changes from the parent
1. **Reduced smoothing window and added Amihud-based liquidity scaling to improve responsiveness to regime shifts.** — High autocorrelation indicates the factor is too slow, leading to excessive penalization via turnover costs and drawdowns. Shortening the DECAYLINEAR window to 30 bars and integrating Amihud liquidity (volatility-adjusted abnormal trading volume) should increase RankIC and signal quality.
2. **Integrated short-term (5-day) Parkinson volatility as a dynamic shock-avoidance filter.** — Adding a faster volatility component allows the signal to dampen positions faster during sudden market turbulence, which is essential to stabilizing the beta-neutral book B2.

