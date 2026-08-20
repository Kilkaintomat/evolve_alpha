# Factor `93678210` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ed7e092a`; explore=`2f316d76`; inspirations=`c8c6f878`, `cca90676`

## Why this mutation
I am combining the microstructure-based alpha mechanism with a robust, volume-weighted trend-following signal to balance responsiveness and persistence. By replacing the overly-sensitive ZSCORE of the prior variant with a more stable, rank-based normalization and reducing the DECAYLINEAR window, I aim to lower turnover while preserving the beneficial capture of intraday liquidity pressure.

## Insights used
- [turnover_reduction]
- [signal_mechanics]
- [new_mechanism]

## Concrete changes from the parent
1. **Implemented volume-weighted VWAP-price divergence and intraday drift as a microstructure signal.** — This replaces noisy return-based momentum with a more structural measure of institutional execution pressure, which is less prone to sudden mean-reversion and provides a better foundation for alpha.
2. **Replaced excessive DECAYLINEAR smoothing (180 days) with a moderate 60-day window and integrated rank-based normalization.** — Reducing the decay window improves responsiveness to changing regimes, while rank-based normalization limits the influence of outliers that previously destabilized the ZSCORE-based signal.

