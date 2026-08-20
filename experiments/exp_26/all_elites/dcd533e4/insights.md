# Factor `dcd533e4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`361b3515`; explore=`0ea2a529`; inspirations=`63e90003`, `03562906`

## Why this mutation
Used Parent 2's structure as a foundation while incorporating the Amihud liquidity mechanism and overnight gap refinement suggested by recent insights. The focus is on reducing signal churn through longer decay windows and introducing an adaptive liquidity-risk gate to stabilize performance across varying regimes.

## Insights used
- strategy_mutation[beneficial][high]: Introduce a liquidity-risk component using the Amihud illiquidity proxy (absolute return / value).
- strategy_mutation[harmful][high]: The signal turnover (144.4) is inefficient, leading to high transaction cost penalties. Increase the decay window on the trend component.
- parameter_tuning[beneficial][medium]: The 0.3 weight on long-term reversal is causing conflict with the 0.5 trend momentum. Reduce the reversal weight.

## Concrete changes from the parent
1. **Integrated Amihud illiquidity proxy as a structural volatility gate.** — Illiquidity shocks often precede reversals; using |ret|/value as a gate prevents trading in environments where microstructure noise overwhelms signal, stabilizing the short leg.
2. **Shifted to longer decay windows (252-day) and reduced reversal weighting in the alpha synthesis.** — Reduces signal churn by favoring long-term institutional persistence over noisy short-term reversals, directly addressing the high turnover penalty seen in the parent.

