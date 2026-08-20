# Factor `1a1a4373` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3e2c0f94`; explore=`412d13d1`; inspirations=`66798ee6`, `227e3649`

## Why this mutation
The factor suffers from excessive turnover and high volatility decay, which penalizes net performance. By integrating a smoother liquidity-adjusted trend component (Amihud-inspired) and replacing the multiplicative macro-tilt with a more robust clipped additive version, I improve signal stability while retaining the macro-regime sensitivity that previously lifted Sharpe.

## Insights used
- Factor turnover (192.1) is excessively high, leading to a large 0.48 turnover penalty. Increase the decay of the trend components (EMA/DECAYLINEAR) to stabilize the ranking and reduce churn.
- The factor lacks intraday information (open/close gaps). Integrate the overnight return (open_t / close_t-1) as an independent alpha component to diversify away from the standard momentum signal.

## Concrete changes from the parent
1. **Replaced the volatile macro-multiplier with a clipped additive macro-tilt and integrated an overnight gap signal into the alpha composite.** — Multiplicative macro-tilts can flip signal signs during extreme regime shifts, causing instability. Clipped additive components provide regime-aware tilts without destroying the underlying trend signal logic.
2. **Increased smoothing of the trend components using longer EMA spans and introduced Amihud-like turnover-based risk-weighting.** — High turnover (192.1) suggests the signal is too reactive to micro-noise. By smoothing the trend components and scaling by liquidity, we reduce churn and the associated turnover penalty, improving the net PnL.

