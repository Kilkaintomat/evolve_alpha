# Factor `01f41464` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`44c94f0c`; explore=`884e6dec`; inspirations=`c6de47e0`, `89f13900`

## Why this mutation
I am stabilizing the liquidity-friction mechanism by introducing a multi-scale Corwin-Schultz approach and incorporating macro-conditioning via the USDRUB trend to improve residual-book stability. These targeted changes address the high IC decay and signal turnover observed in the parent by smoothing the signal with a faster, more responsive EMA window while filtering with macro-regime signals.

## Insights used
- [strategy_mutation][harmful][high]: Factor displays very high signal turnover (63.8) compared to the raw autocorrelation (0.908), suggesting the rank transformation is too sensitive to short-term noise.
- [threshold_tuning][fragile][medium]: The Corwin-Schultz spread proxy uses a 15-day window; consider a multi-scale approach by blending a shorter (5d) and longer (20d) window to stabilize the liquidity friction signal.
- [mechanism_innovation][beneficial][medium]: Introduce a macro-conditioning term by multiplying the signal by the sign of the recent (20d) trend of USDRUB; macro-regime filtering often enhances residual-book stability in the MOEX universe.

## Concrete changes from the parent
1. **Introduced multi-scale liquidity friction estimation by blending Corwin-Schultz spread proxies across short (5d) and long (20d) horizons.** — Single-window estimates of liquidity friction are often noisy; blending scales provides a more robust signal of transitory liquidity shocks, improving the stability of the long-short book.
2. **Incorporated macro-conditioning by conditioning signals on the sign of the 20-day USDRUB trend.** — Conditioning on the local currency regime filters out regime-inconsistent signals, which historically enhances the stability of beta-residual book performance in the MOEX market.
3. **Adjusted the EMA smoothing window to 10 days to balance signal responsiveness with turnover reduction.** — Existing turnover was too high; a 10-day span reduces the churn penalty while maintaining sufficient agility to capture rapid liquidity-driven mean reversion.

