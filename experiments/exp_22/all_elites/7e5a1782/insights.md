# Factor `7e5a1782` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8c3a7f3d`; explore=`56c81c94`; inspirations=`06d3619c`, `3031e11b`

## Why this mutation
Increased the signal decay window and incorporated a macro-filtering mechanism to specifically address the excessive turnover and lack of regime awareness noted in the lineage. By applying Brent oil trend filtering and lengthening the signal persistence, we reduce churn and align the factor with broader market dynamics.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Increased signal smoothing window from 10 to 40 days to reduce turnover.** — High turnover (signal_turnover_ann=56) was a major fitness drag; lengthening the DECAYLINEAR decay window increases signal persistence and lowers the regularizer penalty.
2. **Added a regime-aware binary filter based on Brent oil trends.** — Incorporating the trend of Brent oil prices as a logic gate filters out oil-market noise and captures regime-specific biases, addressing the need for macro-conditioning.

