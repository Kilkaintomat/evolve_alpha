# Factor `946a1952` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6b9a7402`; explore=`44bc2643`; inspirations=`b9d5d384`, `0b4d1f2d`

## Why this mutation
I am combining the liquidity-beta awareness from Parent 2 with the microstructure-driven gap signals to address the high turnover issue. By switching to a 60-day median Amihud measure, I expect to reduce signal churn (turnover_optimization insight) while maintaining the structural integrity of the residual momentum component.

## Insights used
- turnover_optimization
- mechanism_mutation
- strategy_mutation

## Concrete changes from the parent
1. **Increased the liquidity and volatility rolling windows from 20 to 60 days.** — Short windows (20 days) for Amihud and Parkinson measures were creating excess signal churn (turnover_optimization); longer windows (60 days) smooth these metrics and reduce signal sensitivity to transient noise.
2. **Integrated a lagged market-interaction term to capture cross-sectional lead-lag effects.** — Exploiting information diffusion delays via MKT_RET interaction with past asset returns (strategy_mutation insight) adds a new source of alpha distinct from pure momentum.

