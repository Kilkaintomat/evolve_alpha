# Factor `9160d41e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9cbed0db`; explore=`c175950c`; inspirations=`88a25a35`, `55bfd973`

## Why this mutation
The existing strategy suffers from high turnover and style-cloning risks. By decoupling the idiosyncratic signal from the macro-conditioning and incorporating volume-weighted microstructure indicators, we stabilize the factor's information horizon while reducing churn and execution costs.

## Insights used
- strategy_mutation
- mechanism_design
- parameter_tuning

## Concrete changes from the parent
1. **Decouple idiosyncratic return signal and microstructure pressure factor using a weighted linear combination.** — Combining signals without normalization often leads to signal cancellation; by decoupling them, we can tune the contribution of price-volume divergence versus residual returns separately, improving the signal-to-noise ratio.
2. **Replace static EMA smoothing with a rank-based smoothing mechanism on the cross-sectional signal.** — Ranking the signal before aggregation ensures the factor distribution remains stable across time, mitigating the sensitivity to outliers and reducing turnover churn inherent in raw EMA smoothing.

