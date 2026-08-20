# Factor `e338818f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`73af7c4d`; explore=`29f24b2b`; inspirations=`deddb5cc`, `19693515`

## Why this mutation
I synthesized a mechanism combining the price-volume interplay and liquidity-based anomalies. By incorporating VWAP-deviation to measure micro-price pressure and smoothing the signal with DECAYLINEAR, I addressed the high-turnover fragility of the parents while maintaining a low style correlation.

## Insights used
- strategy_mutation
- turnover_optimization
- signal_decomposition

## Concrete changes from the parent
1. **Implemented price-VWAP deviation as a stable microstructure indicator.** — Replacing raw OHLC gaps with (close/vwap - 1) captures liquidity-driven intraday pressure more robustly than simple price differences, helping reduce style correlation with saturated price momentum factors.
2. **Applied DECAYLINEAR smoothing to the final signal.** — High churn directly penalized the fitness through turnover costs; using a 20-day linear decay reduces the factor's sensitivity to daily noise and keeps the autocorrelation within the slow-churn regime.

