# Factor `4a0d1fb0` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`306d1667`; explore=`07b329d7`; inspirations=`d01b05a3`, `d5711b54`

## Why this mutation
I introduced a lead-lag interaction between market returns and individual stock betas to capture slow information diffusion, addressing the style correlation issue. I also replaced the noisy Parkinson range with a more stable, rank-based volatility adjustment to improve Martin recency and signal robustness.

## Insights used
- Introduce a cross-sectional lead-lag factor using lagged market return (mkt.shift(1)) interacted with individual stock beta to capture slow info diffusion.
- Replace volatile Parkinson range normalization with a more stable, rank-based volatility scaling.
- Increase the DECAYLINEAR window in momentum from 360 to 500+ to lower churn and raise fitness.

## Concrete changes from the parent
1. **Incorporated a cross-sectional lead-lag factor by interacting lagged market returns with individual stock beta; specifically calculated as REGBETA(ret, mkt, 60) * mkt.shift(1).** — This captures slow information diffusion (lead-lag effect) which differentiates the mechanism from simple momentum clones and leverages the market's response to systemic information.
2. **Replaced Parkinson-based volatility scaling with a rank-normalized volatility adjustment using a longer decay window (500 bars) for momentum components.** — Extending the decay window reduces churn and the turnover regularizer penalty, while rank-based scaling provides a more stable, distribution-aware normalization compared to range-based metrics.

