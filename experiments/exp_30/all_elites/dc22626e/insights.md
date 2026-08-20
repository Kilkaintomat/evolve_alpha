# Factor `dc22626e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`88afc093`; explore=`ee04f8aa`; inspirations=`cf3b6caa`, `57160801`

## Why this mutation
I am combining the structural liquidity-adjusted momentum from Parent 2 with a more robust decay-weighted signal representation. This addresses the turnover and IC stability issues identified in the insights by replacing naive sums with exponentially decaying components and residualized returns.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced naive TS_SUM with decay-weighted EMA to smooth signal updates and lower turnover.** — High turnover in Parent 2 was driven by unsmoothed returns. EMA-based smoothing reduces noise while maintaining the signal's directional integrity.
2. **Incorporated residualized return components instead of absolute raw returns to capture cross-sectional anomaly.** — Absolute momentum was failing to capture beta-residual performance. Using residualized returns aligns the factor with the fitness metric.

