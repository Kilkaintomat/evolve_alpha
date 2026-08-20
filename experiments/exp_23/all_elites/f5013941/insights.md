# Factor `f5013941` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9b6f20b7`; explore=`5e216568`; inspirations=`1fe090bb`, `cc44f498`

## Why this mutation
The existing factor shows high churn and poor idiosyncratic alpha capture. I am replacing the redundant beta-neutralization with a liquidity-beta mechanism (correlation with market-wide Amihud shocks) and introducing a path-quality filter based on trend R^2 to improve signal persistence and Martin recency.

## Insights used
- [strategy_mutation][harmful][high]: Factor churn is excessive (signal_turnover_ann=227.3) vs autocorr=0.037.
- [strategy_mutation][harmful][medium]: The beta-neutralization (alpha - beta*mkt) is redundant or misapplied.
- [strategy_mutation][fragile][high]: Negative martin_recency (-5.02) suggests intermittent performance. Introduce a path-quality filter (e.g., trend R^2).

## Concrete changes from the parent
1. **Replaced manual beta-neutralization with an Amihud liquidity-beta mechanism.** — Current beta-neutralization is redundant and underperforming. Liquidity-beta better captures MOEX-specific microstructure frictions, which are major drivers of idiosyncratic returns.
2. **Introduced a trend R^2 path-quality filter.** — High factor churn and poor Martin recency suggest the signal is catching mean-reversion noise rather than persistent alpha. A trend quality check ensures we only rank names with stable price behavior.

