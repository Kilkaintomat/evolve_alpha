# Factor `14cab0f2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`327c0a0e`; explore=`e11297d1`; inspirations=`0ec27c92`, `38f312ec`

## Why this mutation
I am introducing a multi-scale microstructure signal that blends high-frequency VWAP-deviation with short-term reversal components to decouple from the current momentum-heavy bias. By increasing the decay window for signal smoothing, I directly address the turnover churn while maintaining responsiveness to alpha-generating liquidity shocks.

## Insights used
- strategy_mutation
- threshold_tuning
- policy_bias_optimization

## Concrete changes from the parent
1. **Integrated a dual-window microstructure signal using VWAP-deviation and a 5-day reversal component.** — This replaces the over-reliance on 252-day trends with granular microstructure data, which helps reduce the style correlation with canonical momentum.
2. **Increased the DECAYLINEAR smoothing window from 8 to 30 bars.** — This directly mitigates the high signal turnover observed in recent lineage (53.8) by imposing a longer-term memory on the ranking, prioritizing persistence over noise.
3. **Added a macro-conditioned tilt using USDRUB trend sign.** — Injecting exogenous context allows the factor to flip or modulate signal intensity based on currency trends, improving rank_icir_recency by capturing regime sensitivities.

