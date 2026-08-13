# Factor `d47af0b4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b9d18694`; explore=`d5055cce`; inspirations=`ba1371c6`, `6c99b1f0`

## Why this mutation
To address the high signal turnover and poor tail risk management (Martin_recency) identified in Parent 2, I have introduced a rolling 20-day mean of VWAP divergence to reduce microstructure noise and a liquidity-based turnover filter. These changes aim to lower churn and stabilize the factor during liquidity-constrained regimes, directly targeting the identified harmful turnover regularizer penalty.

## Insights used
- [strategy_mutation][harmful][high]
- [microstructure_refinement][beneficial][medium]
- [mechanism_design][fragile][medium]

## Concrete changes from the parent
1. **Replaced daily VWAP divergence with a 20-day rolling mean divergence.** — Daily snapshots of VWAP divergence are prone to high-frequency noise; using a rolling mean produces a smoother, more persistent signal that reduces unnecessary rank shifts.
2. **Introduced a liquidity-based turnover filter.** — By checking median daily turnover on a 60-day window, we can set signal values to NaN for illiquid regimes, preventing the book from trading in cost-inefficient periods and lowering transaction-related churn.

