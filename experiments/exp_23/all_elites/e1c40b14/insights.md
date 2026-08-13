# Factor `e1c40b14` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`94dd0eae`; explore=`7c11e029`; inspirations=`ff58441d`, `21ad211f`

## Why this mutation
I am adopting a hybrid approach to address high signal churn and improve RankIC. By incorporating a Corwin-Schultz spread estimator for liquidity and refining the volatility regime gate with a non-linear normalization, I expect to improve both signal persistence (reducing turnover_reg) and stability during volatile regimes (improving ICIR).

## Insights used
- [turnover_optimization]
- [new_mechanism]
- [bias_introduction]

## Concrete changes from the parent
1. **Introduced Corwin-Schultz spread estimator as a microstructure liquidity proxy.** — This captures stock-specific liquidity friction which is more robust than simple volume-based turnover, helping differentiate between genuine trends and noise.
2. **Refined the volatility regime gate using a non-linear tanh scaling.** — Replacing static linear scaling with a sigmoid-like transformation prevents extreme output values in high-volatility regimes, mitigating the impact of outlier volatility spikes on the final rank.

