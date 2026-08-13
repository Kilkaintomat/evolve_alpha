# Factor `38bba9a5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28430cd5`; explore=`5d22257d`; inspirations=`4f08f7e3`, `965869f9`

## Why this mutation
The current signal suffers from extreme turnover and volatility noise due to excessive coupling of short-term and structural components. I decoupled these primitives and introduced rank-based normalization for individual factors to ensure the combiner operates on comparable distributions, aiming to mitigate the high turnover penalty while retaining predictive signals.

## Insights used
- turnover_reduction
- mechanism_overshadowing
- strategy_mutation

## Concrete changes from the parent
1. **Decoupled microstructure friction from momentum components to prevent noise amplification; specifically separated Corwin-Schultz spread from intraday pressure.** — High-churn momentum signals were previously multiplying the liquidity-spread proxy, nullifying its structural stability. Decoupling allows for independent smoothing, which reduces turnover.
2. **Implemented rank-based normalization for individual alpha components before combination; specifically replacing raw arithmetic with RANK().** — Standardizes components to a uniform distribution, preventing outliers in volatility or liquidity metrics (like Corwin-Schultz) from dominating the final alpha rank.
3. **Increased smoothing horizons for low-frequency structural components; specifically moving from 60-day to 252-day EMA for the microstructure component.** — Long-term liquidity signals should be persistent. Using a 252-day EMA enforces this persistence and reduces churn, directly addressing the signal_turnover_ann issue.

