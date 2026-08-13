# Factor `e493ff3b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`07a3beba`; explore=`856b7297`; inspirations=`5b023ca6`, `fdca5b97`

## Why this mutation
The current mechanism is style-crowded and exhibits high signal turnover. I have introduced a macro-regime interaction with USDRUB and a lead-lag mechanism using LAGGED market returns to reduce style correlation while addressing the high turnover through a more robust decay structure.

## Insights used
- strategy_mutation [harmful] [high]
- turnover_optimization [fragile] [medium]
- signal_diversification [beneficial] [high]

## Concrete changes from the parent
1. **Introduced a regime-switching gate by multiplying the signal by the sign of the 60-day USDRUB trend.** — This conditions the trading signal on the macro-environment, reducing reliance on pure momentum and addressing poor martin_recency caused by regime-inconsistent returns.
2. **Added a lead-lag alpha component using the 1-bar lagged market return interaction.** — By incorporating the relationship between today's market move and yesterday's return, we capture cross-sectional lead-lag effects, diversifying away from canonical momentum.
3. **Replaced the Parkinson volatility normalization with a more stable EMA-based smoothing combined with a volume-weighted pressure filter.** — Parkinson range metrics were exacerbating churn; replacing them stabilizes the rank, reducing annual turnover regularizer costs.

