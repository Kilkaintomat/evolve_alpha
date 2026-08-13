# Factor `487ad80f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f96c32e8`; explore=`e97b98d6`; inspirations=`4d17db06`, `79eca52a`

## Why this mutation
This mutation stabilizes the high-turnover signal by increasing the smoothing window (decay 3 to 20) and introducing macro-contextual filtering (USDRUB correlation) to improve regime-dependent performance. These changes directly address the identified turnover penalty and the lack of exogenous risk awareness.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Increased signal smoothing window from 3 to 20 bars to reduce turnover regularizer penalty.** — High annual signal turnover (136.0) significantly penalized fitness; a 20-bar window provides better persistence and reduces the churn costs observed in the parent.
2. **Added a macro-contextual interaction filter using USDRUB momentum.** — Integrating exogenous risk drivers like USDRUB helps neutralize regime-dependent noise, addressing the poor beta-neutral sharpe and improving consistency across market phases.

