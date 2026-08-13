# Factor `561138df` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation and Structural Refinement

**Parents:** exploit=`1232d049`; explore=`ad7dcd5f`; inspirations=`513bb5ac`, `be08b9aa`

## Why this mutation
I integrated a Corwin-Schultz microstructure spread mechanism to target liquidity frictions, combined with a volatility-dampened residual trend. By replacing binary macro-regime signals with a smooth tanh function and optimizing window lengths for signal persistence, the factor is designed to capture structural alpha while minimizing transaction turnover.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][fragile][medium]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Replaced binary macro trend indicators with a smoothed tanh(trend) transformation.** — Binary triggers like np.sign create abrupt signal changes that increase turnover and induce noise; using tanh creates a differentiable transition that allows the factor to adapt smoothly to changing macro environments.
2. **Incorporated a Corwin-Schultz microstructure volatility proxy using daily High/Low extremes.** — Microstructure proxies provide orthogonal information to long-term momentum, helping to differentiate between fundamental trend following and noise-driven liquidity shocks, which improves the resilience of the ranking in a liquid-limited environment.
3. **Normalized signal components prior to ensemble aggregation.** — Standardizing components via RANK before weighting prevents high-variance components from dominating the signal and allows for a more balanced ensemble approach that captures multiple anomalies simultaneously.

