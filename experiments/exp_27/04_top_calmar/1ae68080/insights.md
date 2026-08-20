# Factor `1ae68080` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b12578d6`; explore=`7ebecf96`; inspirations=`3936fa58`, `b56c414b`

## Why this mutation
The parent program suffers from high turnover and noise in the signal construction. By integrating a more robust liquidity-aware component (Amihud-based) and refining the microstructure pressure with a non-linear volatility scaling (Parkinson), we expect to improve the signal-to-noise ratio and reduce churn, ultimately enhancing the Martin ratio and Sharpe.

## Insights used
- turnover_optimization
- volatility_scaling
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented a Parkinson volatility-based scaling factor to replace simple standard deviation normalization.** — Parkinson volatility is more robust to intraday price extremes than standard deviation, providing a more stable signal scaling that is less prone to noise during high-volatility regimes.
2. **Added an Amihud-based liquidity shock component scaled by turnover.** — Integrating a liquidity measure provides information on institutional participation and cost, allowing the signal to prioritize high-conviction moves in liquid names and reducing the impact of microstructure-driven churn.
3. **Increased the DECAYLINEAR smoothing window to 90 bars and used RANK for cross-sectional distribution.** — Extending the smoothing window reduces high-frequency noise and lowers turnover, aligning the signal's decay horizon better with the 126-bar fitness block duration.

