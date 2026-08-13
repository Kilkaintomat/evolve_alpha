# Factor `98b74041` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd0d1c57`; explore=`b46e361e`; inspirations=`dfd77f5a`, `adbfc280`

## Why this mutation
I am introducing a liquidity-adjusted microstructure component using Amihud-style logic (price impact of volume) and replacing the rigid Parkinson-based volatility gate with a non-linear, rank-normalized version to improve historical martin_recency. These changes target the high style correlation and excessive drawdown sensitivity observed in the parent, while preserving the beneficial trend/gap momentum mechanisms.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_refinement

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity impact measure (absolute return / turnover) to refine microstructure divergence; specifically used this to rank-filter signals.** — High volume-adjusted price movement often signals temporary microstructure imbalances; mapping this to the rank ensures we prioritize signals that are robust to liquidity-driven noise.
2. **Replaced the monotonic Parkinson volatility gate with a non-linear exponential decay constraint on Parkinson volatility ranking.** — The previous linear gating was too rigid, penalizing moderate volatility too severely; non-linear scaling allows the factor to be more selective, improving consistency in drawdown periods.

