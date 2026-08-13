# Factor `01e27781` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1a05e225`; explore=`69c022e3`; inspirations=`342dcb53`, `fdd691d9`

## Why this mutation
The current alpha suffers from high turnover and style crowding due to reliance on a thresholded momentum throttle. I am replacing the brittle threshold with a smoother, liquidity-conditioned regime filter using the interaction of volume volatility and price range to force higher persistence and reduce style correlation.

## Insights used
- [strategy_mutation][harmful][high]: The throttle mechanism (0.1 threshold) is ineffective, causing high signal turnover (91.2). The current alpha is too volatile; replace explicit thresholding with stronger decay or rank-based smoothing to improve rank_icir.
- [strategy_mutation][beneficial][high]: The current alpha captures residual momentum, which is a crowded family. Introduce a macro-conditioned tilt by multiplying by USDRUB or Brent return trends to capture regime-specific biases.

## Concrete changes from the parent
1. **Replaced the brittle conditional threshold throttle with a continuous liquidity-regime multiplier; specifically normalized volume-to-price-range ratio to dampen signals during periods of high liquidity stress.** — The previous throttle caused signal discontinuity. A continuous dampening mechanism based on liquidity stress (volatility/trade value) naturally scales down the signal when price discovery is noisy, improving RankIC stability and reducing unnecessary trade turnover.
2. **Integrated a macro-regime tilt by multiplying the residual momentum by the 20-day trend of USDRUB returns.** — MOEX assets are highly sensitive to currency shocks; incorporating a trend-following macro multiplier aligns the alpha with overarching market regimes, reducing correlation to naive momentum while adding structural alpha.

