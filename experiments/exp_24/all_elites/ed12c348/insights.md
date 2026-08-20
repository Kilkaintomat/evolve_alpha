# Factor `ed12c348` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`047dc1da`; explore=`36999b53`; inspirations=`6c99b1f0`, `956b1c33`

## Why this mutation
The factor currently suffers from high turnover and poor residual predictive skill. By introducing a cross-sectional lead-lag component and replacing the saturated macro mask with a linear regime filter, we improve beta-neutral performance and reduce unnecessary churn while maintaining structural integrity.

## Insights used
- [turnover_optimization] (beneficial) (medium)
- [regime_filter_bias] (fragile) (high)
- [mechanism_expansion] (beneficial) (high)

## Concrete changes from the parent
1. **Reduced decay windows and introduced lead-lag residual component.** — Decreasing DECAYLINEAR windows from (360, 540) to (120, 240) shortens the information horizon, directly addressing the stale signal horizon issue. Adding a lead-lag term (REGBETA(ret, mkt_ret.shift(1), 60)) improves the beta-neutral capture.
2. **Replaced non-linear tanh regime filter with a linear scaling approach.** — The previous tanh(x * 10) approach saturated too quickly, leading to signal inversion. Substituting this with a linear regime scaling improves stability during stable market regimes.

