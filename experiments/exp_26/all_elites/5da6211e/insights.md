# Factor `5da6211e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f7a6fb16`; explore=`0a9d938d`; inspirations=`3549d991`, `26a44490`

## Why this mutation
The original factors over-emphasized high-frequency microstructure noise, leading to extreme turnover and penalizing fitness. I replaced this with an exogenous regime-aware liquidity-trend mechanism that incorporates USDRUB market-regime biases and volume-weighted price momentum, aiming for higher signal persistence and lower turnover.

## Insights used
- mechanism_innovation
- strategy_mutation
- parameter_tuning

## Concrete changes from the parent
1. **Replaced high-frequency OHLC microstructure signals with a volume-weighted price-momentum factor conditioned by exogenous macro regime trends (USDRUB).** — High-frequency signals were failing due to excessive turnover costs. By switching to a volume-weighted price trend and conditioning it on macro regimes, we capture structural alpha that persists longer and is less prone to noise.
2. **Added EMA smoothing to the factor construction and final cross-sectional rank normalization.** — Smoothing reduces signal noise, which directly addresses the high turnover and autocorrelation issues observed in the previous lineage, leading to a more stable ranking.

