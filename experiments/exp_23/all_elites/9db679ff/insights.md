# Factor `9db679ff` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`95de52fc`; explore=`7b2d696b`; inspirations=`f0eb12c4`, `cd11ea1a`

## Why this mutation
The current factor shows high signal autocorrelation and inefficient turnover despite strong core performance. I will reduce the EMA smoothing window and apply a non-linear power-transform to the rank indicators to amplify signal tails, which should increase differentiation and recency sensitivity.

## Insights used
- turnover_optimization[beneficial][high]
- strategy_mutation[beneficial][medium]
- threshold_tuning[rigid][medium]

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 10 to 5 bars and introduced a SIGNEDPOWER(rank, 1.5) transform to momentum and institutional flow components.** — Reducing the EMA window improves signal responsiveness to recent regimes (addressing high autocorrelation), while the power transform non-linearly amplifies high-conviction signals at the tails, improving the RankIC information ratio.
2. **Shortened the spread_proxy EMA window from 20 to 8 bars.** — Shortening the window for microstructure noise captures transient patterns before they are fully integrated into price, reducing lag and lowering the effective turnover of the signal book.

