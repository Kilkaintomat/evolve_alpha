# Factor `c80f2464` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f7a6fb16`; explore=`0a9d938d`; inspirations=`3549d991`, `1af7adb1`

## Why this mutation
The current mechanisms are either too redundant with momentum (Parent 1) or too high-frequency/volatile (Parent 2). I synthesized a new mechanism combining a liquidity-weighted relative strength indicator with an exogenous macro regime filter (Brent oil price) to capture structural alpha, while using EWMA smoothing to address the high turnover penalty.

## Insights used
- mechanism_oversimplification
- strategy_mutation
- mechanism_reorientation

## Concrete changes from the parent
1. **Integration of an exogenous macro regime filter (Brent oil) into a liquidity-adjusted relative strength indicator.** — By scaling the internal momentum signal by a macro-regime variable, we shift the mechanism from static price-pattern mining to regime-aware alpha, reducing style correlation with pure momentum clones.
2. **Smoothing of cross-sectional signal outputs using EWMA to reduce turnover regularizer penalty.** — High turnover (200+) was the primary fitness killer; applying a 20-bar EWMA significantly stabilizes the signal ranking and lowers the turnover regularizer.

