# Factor `4c4e83b8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`69548b5d`; explore=`2b4f4f2a`; inspirations=`8cd9bb86`, `c448e4fc`

## Why this mutation
This model shifts from a basic short-term reversal mechanism to a microstructure-informed approach by integrating turnover-weighted price-range oscillators and macro-regime conditioning. By introducing Parkinson-range volatility normalization and longer-term signal smoothing, the factor reduces turnover and improves drawdown consistency, addressing the key fitness regressions observed in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated microstructure signals by combining a relative price-range oscillator with normalized turnover, scaled by Parkinson-range volatility.** — Moving beyond raw price levels to relative range positioning better captures microstructure frictions and mean-reversion anomalies, while Parkinson range volatility provides a more robust normalization than standard deviations during high-volatility spikes.
2. **Introduced macro-conditioning using USDRUB trend and applied long-window signal smoothing.** — Integrating macro-regime sensitivity provides regime-based nuance, improving RankIC persistency, and the 60-day smoothing significantly lowers signal turnover, which is critical for satisfying the turnover regularizer.

