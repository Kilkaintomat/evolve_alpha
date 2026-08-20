# Factor `f35780cf` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b56c414b`; explore=`8686e5da`; inspirations=`81ec65e2`, `ab7dba7b`

## Why this mutation
I am combining the robust microstructure gap-drift decomposition from the first parent with a localized, rank-based liquidity-beta interaction to replace the stale global correlation metrics in the second parent. This addresses the high turnover and signal decay while introducing a non-linear interaction to differentiate the factor from canonical momentum styles.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [microstructure_mechanism]

## Concrete changes from the parent
1. **Implemented a liquidity-beta interaction using the correlation between stock-level volume and market-wide changes, replacing static volume metrics.** — This captures latent microstructure frictions and liquidity risk premia that are not exploited by simple volume-based signals, improving the factor's uniqueness.
2. **Shifted to rank-normalization within 5-bar rolling windows for microstructure components, replacing global Z-scoring.** — This preserves cross-sectional relative strength and mitigates sensitivity to regime shifts, preventing the signal from being dominated by extreme outliers.

