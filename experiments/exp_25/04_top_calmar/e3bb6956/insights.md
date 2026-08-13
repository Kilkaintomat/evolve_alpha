# Factor `e3bb6956` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d90f8c2f`; explore=`cd906b01`; inspirations=`d2521ab1`, `a5c24f59`

## Why this mutation
The previous mechanism suffered from extreme turnover and low signal persistence due to high-frequency components. By introducing the Amihud illiquidity ratio and replacing volatile trend indicators with a multi-scale liquidity-volatility hybrid, we aim to extract a structural anomaly that is less sensitive to microstructure noise and more aligned with long-term liquidity risk premia.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][fragile][medium]
- [parameter_tuning][harmful][high]

## Concrete changes from the parent
1. **Replaced high-frequency trend-microstructure interaction with a multi-scale liquidity anomaly based on the Amihud illiquidity ratio.** — High-frequency trends were generating excessive churn. The Amihud ratio captures structural liquidity costs over a longer horizon (rolling 126 bars), which is inherently more stable and less prone to microstructure noise.
2. **Implemented adaptive volatility-based volume scaling using SIGNEDPOWER to dampen outlier influence.** — Standard scaling (TS_STD) was too sensitive to outliers. SIGNEDPOWER allows for a non-linear, robust transformation of volume shocks, improving robustness in regimes with varying market depth.

