# Factor `6e470d93` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbb84f6c`; explore=`45637f83`; inspirations=`bee5edcc`, `76e1a172`

## Why this mutation
The current mechanism suffers from high turnover and inconsistent performance (negative Martin recency). I am introducing a more responsive microstructure filter based on Corwin-Schultz spread estimates and replacing the rigid trend/reversion weighting with a volatility-normalized, regime-aware structure to improve both turnover and signal consistency.

## Insights used
- [turnover_reduction][beneficial][high]
- [strategy_mutation][fragile][high]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Replaced the simple Close/VWAP divergence with a Corwin-Schultz microstructure spread proxy.** — Corwin-Schultz estimates provide a more robust measure of transaction costs compared to simple price-to-VWAP ratios, allowing the factor to better avoid illiquid, high-spread names and reduce style correlation with standard reversal factors.
2. **Implemented volatility-normalized scaling using a 60-day rolling ZSCORE of returns.** — Scaling by local return volatility instead of fixed windows or Parkinson ranges allows the strategy to adapt to changing volatility regimes, improving the consistency of performance (Martin Recency) across different market cycles.

