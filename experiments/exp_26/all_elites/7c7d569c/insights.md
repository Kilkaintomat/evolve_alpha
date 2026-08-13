# Factor `7c7d569c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19095e48`; explore=`53e2ed4b`; inspirations=`776b9f9d`, `56d17753`

## Why this mutation
The prior signal suffered from high turnover and noise-sensitivity. I replaced the simple sum with a rank-normalized ensemble and increased smoothing to capture longer-term alpha, effectively balancing the microstructure signals while reducing churn as suggested by turnover_reg and Martin recency insights.

## Insights used
- turnover_optimization
- microstructure_expansion
- martin_recency_improvement

## Concrete changes from the parent
1. **Replaced simple signal summation with rank-normalized components and increased EMA window to 30 days.** — Normalizing components via rank prevents individual signals with high variance (like Amihud) from dominating the final factor, while increasing the smoothing window reduces churn, which directly addresses the high signal_turnover_ann penalty.
2. **Integrated Close-VWAP divergence and intraday return gaps as core alpha sources.** — These microstructure signals provide information independent of low-frequency trends, allowing for better residual alpha capture and improved diversification in the beta-neutral book.

