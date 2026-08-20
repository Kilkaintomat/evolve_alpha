# Factor `3087aeb3` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`88597396`; explore=`a03151d1`; inspirations=`f7fd1e3a`, `4ab2ded5`

## Why this mutation
The current model suffers from excessive signal churn and inconsistent performance across volatility regimes. By integrating risk-adjusted momentum with a longer decay window and using ZSCORE for cross-sectional normalization, we stabilize the ranking mechanism and reduce turnover costs.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][beneficial][medium]
- [risk_normalization][beneficial][medium]

## Concrete changes from the parent
1. **Replaced RANK-based normalization with ZSCORE for microstructure features to maintain robust distribution properties without losing information on extreme values.** — ZSCORE provides a better balance between signal sensitivity and cross-sectional consistency than simple ranking, which discards magnitude information.
2. **Increased the DECAYLINEAR smoothing window from 45 to 100 bars.** — Expanding the decay window significantly reduces rank volatility, lowering turnover costs and improving the signal-to-noise ratio in the fitness evaluation.
3. **Synchronized volatility dampening by using Parkinson volatility to scale the momentum feature.** — Aligning risk-normalization metrics creates a more consistent 'quality' signal, improving the factor's ability to discriminate between high-conviction trends and noise.

