# Factor `332284ef` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9e17db4e`; explore=`bb5947ca`; inspirations=`49183919`, `148727d0`

## Why this mutation
I am incorporating a macro-regime sensitive component (USDRUB correlation) to improve style diversification and reduce crowding, while preserving the stable Parkinson-volatility-scaled trend mechanism. By combining these, I expect to achieve better regime-dependent alpha performance and improve the Martin ratio.

## Insights used
- style_diversification
- turnover_optimization
- signal_components

## Concrete changes from the parent
1. **Integrated a 60-day rolling correlation between individual stock returns and USDRUB as a regime-dependent multiplier.** — This moves the factor away from pure momentum clones by introducing macro-regime sensitivity, helping to lower style_max_corr and tap into uncrowded predictive signals.
2. **Increased signal smoothing by extending DECAYLINEAR to 80 days.** — Signal turnover (12.4) is currently above the desired target; this aggressive smoothing further reduces churn to improve the regularized fitness.

