# Factor `a71a508a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e76ae531`; explore=`95b02dd8`; inspirations=`1d3dfb05`, `44630b65`

## Why this mutation
I transformed the brittle price-only reversal mechanism into a volatility-scaled, liquidity-adjusted factor. By integrating the Amihud illiquidity ratio and volatility normalization, the signal now captures microstructure-based anomalies while significantly reducing turnover through EMA smoothing.

## Insights used
- [mechanism_expansion][beneficial][high]
- [turnover_tuning][fragile][medium]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Implemented volatility-normalized microstructure signal; specifically used (abs(ret) / value) modulated by cross-sectional SCALE.** — Incorporating volume-based illiquidity data provides a structural edge distinct from price-only momentum, which addresses the style-diversification and mechanism-expansion constraints.
2. **Added EMA-based signal smoothing to reduce turnover regularizer.** — High turnover was a primary fitness cost; EMA smoothing (window=20) improves signal persistence and lowers trading costs, directly impacting the turnover regularization.
3. **Introduced volatility scaling using TS_STD of returns.** — Normalizing by trailing volatility dampens signals in noisy, high-uncertainty regimes, addressing the negative performance identified in high-volatility market episodes.

