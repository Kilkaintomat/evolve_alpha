# Factor `e5ed4998` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`4a0a303e`; explore=`372753ca`; inspirations=`afa901a8`, `26fc585b`

## Why this mutation
The previous momentum-based models suffered from high autocorrelation and style crowding (style_max_corr ~0.75). I replaced the simple return-based MACD with a microstructure-informed signal that uses the divergence between daily close prices and VWAP, weighted by daily turnover ratio to emphasize liquid, volume-confirmed price movements.

## Insights used
- [strategy_mutation][harmful][high]: Factor uses triple-smoothed log-price return, showing excessive autocorrelation (0.987).
- [strategy_mutation][beneficial][high]: The factor relies solely on close price. Incorporate 'value' (ruble turnover) or 'turnover' (ratio) to weight the price momentum.
- [mechanism_diversity][beneficial][medium]: The factor relies solely on close price returns. Incorporate 'volume' or 'turnover' data to capture liquidity-based anomalies.

## Concrete changes from the parent
1. **Replaced price-only momentum with a VWAP-divergence mechanism scaled by daily turnover.** — By measuring (Close / VWAP - 1), we capture price pressure relative to the average transaction price, which provides a more robust signal than raw momentum. Scaling this by volume (turnover) ensures the signal prioritizes high-confidence, liquid-confirmed market moves, reducing noise and style correlation.
2. **Introduced cross-sectional scaling via ZSCORE to improve signal separation.** — Replacing raw values with normalized cross-sectional rankings improves the separation of the top and bottom tails, which is crucial for the beta-neutral book's alpha generation.

