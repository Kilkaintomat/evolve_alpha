# Factor `53e2ed4b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`915e6589`; explore=`37f416dd`; inspirations=`cc92a648`, `95e5bf42`

## Why this mutation
I am combining the robust volume-conditioned microstructure pressure from the high-performing parent with a new Amihud-liquidity component to improve alpha quality. By incorporating liquidity-shock normalization and z-scoring, I address the high-turnover drag and low-IC issues identified in the lineage, while maintaining the beneficial EMA smoothing structure.

## Insights used
- [turnover_optimization]beneficialhigh
- [mechanism_tuning]fragilemedium
- [mechanism_change]beneficialhigh

## Concrete changes from the parent
1. **Integration of Amihud liquidity (absolute return over ruble turnover) and Z-score normalization for each sub-component.** — Normalizing components before combination ensures that no single feature dominates the ranking, while Amihud-based liquidity shocks offer a more stable alpha source than raw high-volume correlation.
2. **Shortened the noise-reduction EMA window and applied volatility scaling.** — Decreased EMA span to better match the information decay horizon (4.4 bars) and introduced volatility scaling to suppress noise-driven signals, directly tackling the negative Martin Recency and high turnover.

