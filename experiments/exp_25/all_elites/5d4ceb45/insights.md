# Factor `5d4ceb45` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9e5145f3`; explore=`a18713e0`; inspirations=`2bad61d4`, `39ca3e48`

## Why this mutation
I have replaced the noisy, inefficient multiplicative interaction of four signals with a robust, additive ZSCORE-based architecture. To address the high turnover and signal decay issues noted in the lineage, I introduced a non-linear curvature for intraday pressure and a more stable, volatility-floor normalized overnight gap measure.

## Insights used
- strategy_mutation
- policy_bias_optimization
- mechanism_design

## Concrete changes from the parent
1. **Transitioned from multiplicative signal fusion to additive ZSCORE components to prevent outlier dominance and signal cancellation.** — Multiplicative signals are highly sensitive to zeros and noise amplification; additive ZSCORE normalization ensures each component contributes equally to the signal formation.
2. **Implemented non-linear curvature for intraday pressure using SIGNEDPOWER and a volatility-floor normalization for the overnight gap.** — SignedPower allows the model to capture extreme microstructure deviations more effectively, while the volatility floor prevents the gap signal from exploding during low-volatility regimes.

