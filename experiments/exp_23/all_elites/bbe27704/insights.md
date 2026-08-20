# Factor `bbe27704` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b8eb7054`; explore=`3ffe28b3`; inspirations=`e6e8cf89`, `ff58441d`

## Why this mutation
I am stabilizing the high-turnover microstructure signal by replacing the multiplicative product with a robust weighted average and integrating a decay-smoothed overnight gap signal. This reduces turnover-induced penalties and improves the signal's information horizon, addressing the negative Martin ratio by dampening volatile outlier allocations.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced multiplicative product of components with a weighted linear combination.** — Multiplicative signals are prone to extreme outlier values which destabilize the ranking and inflate turnover. A weighted average provides a more controlled distribution of alpha, improving signal stability and reducing extreme allocation shifts.
2. **Integrated an overnight gap signal (Open/Close ratio) to capture microstructure lead-lag effects.** — Adding the overnight gap component provides a complementary source of information to the mid-day VWAP divergence, diversifying the alpha sources and improving the information horizon of the signal.
3. **Increased smoothing windows (DECAYLINEAR) for microstructure components.** — Increasing the decay window for liquidity and price-divergence signals directly addresses the high turnover penalty by creating a lower-churn ranking that adheres better to the T+1 execution constraints.

