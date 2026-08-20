# Factor `d7eaa9a6` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1f5e5aa4`; explore=`5c9f7ae3`; inspirations=`372753ca`, `4a0a303e`

## Why this mutation
The mutation replaces the high-turnover, noisy intraday price-range signal with a more robust Volume-Weighted Average Price (VWAP) deviation measure, which is known to be less sensitive to microstructure noise. By applying an exponential moving average (EMA) to the VWAP divergence, we reduce signal churn and stabilize the ranking, directly addressing the identified high turnover and low information decay issues.

## Insights used
- [mechanism_mutation][harmful][high]
- [mechanism_search][neutral][high]
- [turnover_optimization][fragile][medium]

## Concrete changes from the parent
1. **Replaced raw intraday wick ratio with a VWAP-based price pressure metric (price / vwap - 1) smoothed via EMA.** — Moving from intraday wick ratios to price-VWAP deviations captures institutional execution patterns rather than noise. The EMA smoothing mitigates the high churn observed in the parent, helping to move turnover toward the targeted <10x annual range.

