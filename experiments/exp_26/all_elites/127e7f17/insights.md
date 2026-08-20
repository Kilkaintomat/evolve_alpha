# Factor `127e7f17` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5679cff1`; explore=`fa66ff83`; inspirations=`48bf0958`, `3ae71d4f`

## Why this mutation
The current signal suffers from high turnover and poor decay, likely due to a fragile multi-component blend. I am replacing the complex lead-lag mechanism with a more robust, liquidity-adjusted momentum signal that leverages the Parkinson range to gate entries and Amihud-based turnover filtering to reduce signal churn.

## Insights used
- [strategy_mutation][beneficial][high]
- [signal_decay][harmful][high]
- [mechanism_exploration][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the brittle lead-lag and gap-fill signal components with a single, liquidity-adjusted momentum factor.** — Combining weak, high-churn signals into a single, more stable momentum factor reduces signal turnover and improves the consistency of the rank ordering, which is essential for minimizing the turnover regularizer penalty.
2. **Integrated Parkinson range volatility as a non-linear gate for signal entries.** — Parkinson range volatility is a more robust, range-based estimator of idiosyncratic risk than rolling return standard deviation, allowing for better identification of 'noise' assets and improving the stability of the beta-neutral execution book.

