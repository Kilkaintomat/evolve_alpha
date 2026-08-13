# Factor `1e4226eb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`65137898`; explore=`c7b14a75`; inspirations=`435ad55b`, `3950e125`

## Why this mutation
The current signal suffers from high turnover and style crowding due to linear interactions. I am introducing non-linear smoothing via DECAYLINEAR for the constituent alpha components and replacing the global ZSCORE with a constrained RANK approach to enforce cross-sectional stability, while integrating a volatility-scaled microstructure filter to manage risk.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated an exponential decay-based turnover regularizer to smooth component signals before final combination.** — High signal turnover was identified as a primary drag on fitness. Smoothing individual components before aggregation reduces rank jitter and stabilizes the resulting book.
2. **Replaced global ZSCORE with RANK for microstructure components and the final signal construction.** — ZSCORE is overly sensitive to outliers in microstructure data (Amihud/Parkinson); RANK ensures a robust, distribution-agnostic cross-sectional ordering that reduces churn in the long-only portfolio.

