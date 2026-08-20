# Factor `e90a4649` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`88b7a847`; explore=`258e9d43`; inspirations=`1701fb4e`, `3c95b23f`

## Why this mutation
I am refining the momentum-microstructure ensemble by introducing a short-term reversal component (5-day return) to balance the long-term momentum decay, and normalizing the VWAP divergence via ZSCORE to prevent volume-spike outliers from biasing the ranking. These changes directly address the identified high turnover and signal inconsistency patterns while leveraging the strong recency-rankICir observed in the lineage.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_design

## Concrete changes from the parent
1. **Incorporated a 5-day return reversal component to the ensemble alpha.** — Adding a short-term reversal mechanism diversifies the style beyond long-term momentum, which helps dampen drawdowns and improves the consistency of the signal across different market regimes.
2. **Normalized the volume-weighted VWAP divergence using ZSCORE.** — Raw volume-weighted metrics are highly sensitive to sporadic volume spikes; ZSCORE normalization ensures that microstructure signals remain comparable across assets regardless of their absolute trading volume, improving stability.
3. **Reduced EMA and DECAYLINEAR smoothing windows.** — High autocorrelation indicates excessive lag. Reducing these windows increases factor responsiveness to current market information, thereby lowering signal turnover which is essential for maximizing the fitness metric.

