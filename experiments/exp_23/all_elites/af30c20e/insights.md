# Factor `af30c20e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`69a9b5e1`; explore=`94dd0eae`; inspirations=`7c11e029`, `21ad211f`

## Why this mutation
The factor suffers from high turnover (128.6) and high rank autocorrelation. I am reducing the signal bandwidth by introducing a long-term (252-bar) decay and incorporating microstructure frictions (Corwin-Schultz spread) to replace high-churn components, balancing stability with predictive signal quality.

## Insights used
- turnover_optimization
- new_mechanism
- volatility_scaling

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread estimator for liquidity-based anomaly capture.** — Provides a robust microstructure friction signal that is less prone to the high churn of volume-based imbalance metrics, improving rank persistence.
2. **Increased signal smoothing to 252 bars using DECAYLINEAR to lower annual turnover.** — High turnover (128.6) is the primary fitness drag; increasing the decay window forces the model to prioritize persistent, structural sources of alpha.
3. **Refined volatility regime gate by replacing RANK with ZSCORE for scaling.** — Using ZSCORE over RANK for volatility scaling better captures the distribution tails of risk, preventing unstable risk regimes from dominating the cross-section.

