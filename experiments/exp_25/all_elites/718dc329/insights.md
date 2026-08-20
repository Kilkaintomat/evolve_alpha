# Factor `718dc329` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`83a02c97`; explore=`da4f5e5e`; inspirations=`62aaa64c`, `a795b88c`

## Why this mutation
I am replacing the noisy boolean logic with a continuous, trend-following rank-based signal to reduce turnover and align with the target 0.9 autocorrelation. By integrating a VWAP-divergence anomaly conditioned on a macro-signal (USDRUB), I am shifting the mechanism from raw volume correlation to liquidity-based microstructure, which addresses the low IC issue and turnover penalty.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced boolean signal (t1 < t2) with a continuous Z-scored rank difference.** — Boolean gates produce high-frequency churn and extreme turnover; continuous rank differences provide smoother transitions, directly addressing the high turnover penalty and improving signal stability.
2. **Incorporated USDRUB macro-conditioning into price-liquidity signal.** — Conditioning micro-signals on macro-regimes (USDRUB trend) adds depth to the anomaly, moving beyond style-crowded volume correlation to capture regime-sensitive liquidity patterns.

