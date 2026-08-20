# Factor `8035b149` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5ab777b`; explore=`8a90f8b8`; inspirations=`f6b662a2`, `5b2c6783`

## Why this mutation
I synthesized the volume-based momentum from Parent 1 with the regime-aware macro-conditioning and volatility-scaling insights derived from Parent 2. By introducing a decay-weighted price-volume momentum measure residualized against market trends, I expect to reduce stylistic cloning while improving turnover-adjusted fitness.

## Insights used
- strategy_mutation
- mechanism_expansion
- turnover_optimization

## Concrete changes from the parent
1. **Implemented a decay-weighted volume-price momentum signal residualized against market trends.** — This replaces the simple unweighted volume RSI with a smoother decay-weighted signal, reducing turnover churn and aligning better with beta-neutral performance goals.
2. **Incorporated USDRUB price trends as a macro-conditioning filter.** — By scaling the momentum signal by the recent trend in USDRUB, the factor becomes regime-aware, helping it distinguish between price-action anomalies and systematic market shifts.

