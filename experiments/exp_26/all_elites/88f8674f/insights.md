# Factor `88f8674f` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`113e987d`; explore=`5c7cab1c`; inspirations=`fa7605a7`, `0aaf04ec`

## Why this mutation
The new mechanism shifts from simple price momentum to a price-volume interplay anomaly using the correlation between volume changes and intra-day price gaps. This exploits the underexplored intraday vs overnight gap effect and incorporates liquidity-weighted scaling to improve signal robustness.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanics_shift][beneficial][high]
- [style_diversification][beneficial][high]

## Concrete changes from the parent
1. **Implemented a price-volume interaction mechanism using the cross-sectional correlation between logarithmic volume growth and price gap returns.** — Moving away from price-only momentum reduces style correlation; using the correlation between volume and price gaps captures market microstructure inefficiencies that momentum factors ignore.
2. **Introduced liquidity-weighting by scaling the final signal with the 'turnover' feature.** — Scaling by turnover helps filter out noise from illiquid names that typically inflate turnover costs and contribute to poor Martin ratios.

