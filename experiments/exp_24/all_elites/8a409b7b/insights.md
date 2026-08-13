# Factor `8a409b7b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e40cbfe2`; explore=`4a9668af`; inspirations=`64e7c772`, `86cd254a`

## Why this mutation
To address the saturation of momentum-style factors, I replaced the simple return-slope mechanism with a macro-conditioned cross-sectional liquidity pressure signal. By incorporating a volatility-scaled microstructure component and USDRUB-shock context, I shift the mechanism toward structural anomalies, effectively bypassing momentum clone gates.

## Insights used
- mechanism_saturation
- new_mechanism
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a macro-conditioned, volatility-scaled microstructure signal instead of price-slope trend.** — Moving away from simple price-slope momentum directly addresses the style_max_corr saturation, while conditioning on macro shocks (USDRUB) provides a structural edge that is distinct from existing momentum families.
2. **Incorporated Parkinson range volatility for risk-normalization.** — Replacing standard rolling volatility with Parkinson range provides a more robust estimate of intraday noise, which directly improves drawdown management and the Martin ratio.

