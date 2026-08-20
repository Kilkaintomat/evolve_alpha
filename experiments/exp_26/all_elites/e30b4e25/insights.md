# Factor `e30b4e25` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd0d1c57`; explore=`b46e361e`; inspirations=`dfd77f5a`, `c3628a96`

## Why this mutation
I am introducing a liquidity-adjusted microstructure reversal mechanism by incorporating the Amihud liquidity measure to stabilize the signal in turbulent markets. This should alleviate the high turnover penalty observed in the lineage while further decorrelating from standard momentum style factors.

## Insights used
- turnover_optimization
- strategy_mutation
- alpha_mechanics

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity filter to modulate the microstructure reversal signal.** — By scaling the Close/VWAP reversion signal by the inverse of the Amihud ratio (turnover/volume), we prioritize mean reversion in high-liquidity stocks where execution is efficient, reducing the impact of spurious price noise in illiquid names.
2. **Shifted to a more persistent trend decay window (252-day) and introduced a regime-aware volatility gate.** — Extending the lookback in trend and liquidity metrics reduces signal churn (turnover), directly addressing the turnover regularizer penalty. The Parkinson gate is now more robust by using a rank-based non-linear power transform.

