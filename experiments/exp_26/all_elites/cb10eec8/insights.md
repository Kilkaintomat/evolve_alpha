# Factor `cb10eec8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5b5f76b2`; explore=`4a5feb5b`; inspirations=`2b706ae9`, `54aa56bb`

## Why this mutation
The current mechanism relies on conviction-weighted momentum and beta-neutralization, but suffers from high turnover and inconsistent recent performance. I am introducing a dual-layer decay filter and enhancing the liquid-tier focus to improve turnover metrics and stabilize the factor, while preserving the proven Parkinson volatility risk-scaling.

## Insights used
- [turnover_reduction][beneficial][high]
- [parameter_tuning][fragile][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Introduced a hierarchical signal smoothing mechanism using a cascaded DECAYLINEAR filter and liquidity-tier weighting.** — Cascading smoothing reduces high-frequency signal churn (improving autocorrelation toward 0.9) and prioritizes highly liquid, actionable names to reduce slippage and drawdown.
2. **Integrated an explicit overnight-gap reversal component (-1 * overnight).** — Overnight information often leads to intraday overreaction; explicitly capturing this reversal component provides an orthogonal alpha signal to the conviction-weighted momentum.
3. **Adjusted Parkinson volatility rank window to 90 bars.** — Shrinking the lookback window from 252 to 90 allows the risk-scaling mechanism to adapt more rapidly to local volatility regime changes, improving recent performance.

