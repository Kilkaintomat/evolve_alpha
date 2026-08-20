# Factor `3f5eba85` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2f216b10`; explore=`fabb53b6`; inspirations=`868c33a9`, `c3c2984d`

## Why this mutation
This mutation implements a macro-conditioned reversal mechanism that blends gap-based exhaustion signals with short-term price drift and market-wide liquidity shocks. By incorporating a macro-tilt (USDRUB trend) and a non-linear interaction between VWAP pressure and abnormal volume, the model addresses current weaknesses in signal responsiveness while maintaining liquidity awareness.

## Insights used
- The 126-bar EMA smoothing is excessive (autocorr 0.994), causing high signal lag. Reduce the EMA window to 20-60 to improve the IC decay horizon and sensitivity to recent market regime shifts.
- Introduce a macro-conditioned tilt by multiplying the factor by the sign of the USDRUB trend (EMA(usdrub, 20) - EMA(usdrub, 60)) to adapt to FX-related volatility regimes common in MOEX.
- The factor currently misses short-term drift. Add a 5-day return component (RET(5)) to capture short-term momentum which often complements reversal signals in the MOEX liquidity profile.

## Concrete changes from the parent
1. **Replaced high-persistence 126-bar EMA smoothing with a dynamic combination of 20-day and 60-day windows.** — High autocorrelation indicates the previous factor was too sluggish. Shortening the smoothing windows improves sensitivity to market regime changes and reduces lag in the reversal signal.
2. **Added macro-conditioning via the USDRUB trend sign and a 5-day return component (RET(5)).** — Integrating FX-regime indicators and short-term drift captures systematic risk and momentum characteristics that were missing, improving the factor's stylistic diversity and predictive power.

