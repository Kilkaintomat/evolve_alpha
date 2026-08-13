# Factor `9dee32bf` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`372753ca`; explore=`4a0a303e`; inspirations=`afa901a8`, `bf9070af`

## Why this mutation
The new mechanism replaces price-only momentum with a volume-weighted VWAP-close divergence and a range-based volatility component. This shift reduces style correlation by moving into microstructure-driven territory and addresses excessive turnover by using smoothed inputs rather than high-autocorrelation log-returns.

## Insights used
- strategy_mutation
- mechanism_diversity
- turnover_optimization

## Concrete changes from the parent
1. **Replaced pure price momentum with VWAP-close divergence weighted by normalized volume.** — VWAP-close divergence captures microstructure 'pressure' as prices revert to the volume-weighted average, providing a more robust signal than raw price trends while reducing correlation with canonical style anchors.
2. **Integrated range-based volatility (High/Low) to normalize signals and manage drawdown.** — Parkinson-like range volatility adjustments help stabilize the factor cross-sectionally, mitigating the deep drawdowns observed in price-only momentum strategies.

