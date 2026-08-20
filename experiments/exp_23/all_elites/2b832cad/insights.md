# Factor `2b832cad` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e788db0b`; explore=`0150167a`; inspirations=`cf3d1828`, `bb524b06`

## Why this mutation
I am preserving the successful liquidity-adjusted momentum core of the parent while introducing a macro-regime filter based on USDRUB trends and a Parkinson range volatility component to dampen noise. This approach synthesizes the proven stability of the parent with the macro-sensitivity and regime-adaptive logic suggested by the insights.

## Insights used
- The current liquidity proxy (momentum/volume) is highly correlated with price momentum (style_max_corr 0.76). Introduce a nonlinearity or interaction with turnover ratio to reduce style overlap.
- The signal ignores daily return dispersion (Parkinson range). Incorporate high/low ratio or log(high/low) to measure volatility beyond simple TS_STD of returns.
- The factor lacks a macro-conditioned tilt. Multiply the momentum component by a signed trend of USDRUB or Brent.

## Concrete changes from the parent
1. **Introduced a regime-adaptive macro filter and Parkinson-range volatility adjustment.** — By multiplying the momentum signal by a USDRUB trend and dividing by the Parkinson range, the factor becomes more responsive to currency-linked volatility regimes, reducing reliance on simple price trends.
2. **Replaced absolute volume with turnover ratio for cross-sectional liquidity.** — Normalizing by shares outstanding creates a uniform metric across stocks of different sizes, effectively reducing the large-cap bias in the liquidity proxy.

