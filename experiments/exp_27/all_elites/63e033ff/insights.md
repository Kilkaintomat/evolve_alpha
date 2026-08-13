# Factor `63e033ff` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e466e03f`; explore=`01d282c5`; inspirations=`e9adc88b`, `fd358808`

## Why this mutation
The legacy factor suffered from extreme rank autocorrelation and high signal turnover caused by naive additive composites. I have replaced the additive structure with an interaction-based signal using a volatility-adjusted overnight gap and a microstructure-based liquidity shock, removing the brittle DECAYLINEAR smoothing to better capture immediate intraday alpha.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_design

## Concrete changes from the parent
1. **Replaced additive composite signal with an interaction-based mechanism utilizing a volatility-adjusted overnight gap and a Parkinson range-based liquidity filter.** — Additive signals are often noisy and lead to high rank autocorrelation. Interaction-based alpha, particularly when gated by volatility, helps isolate specific regime-consistent price discovery patterns, reducing redundant information and improving signal purity.
2. **Removed long-period DECAYLINEAR smoothing in favor of raw microstructure sensitivity.** — The legacy approach forced persistence on inherently ephemeral alpha, resulting in poor turnover and information leakage. By removing this, the model can react immediately to microstructure anomalies, improving the IC decay horizon.

