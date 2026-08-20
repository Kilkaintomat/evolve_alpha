# Factor `18cb9192` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e8858b30`; explore=`72be62d8`; inspirations=`2570b99c`, `bd9674a3`

## Why this mutation
The previous momentum-slope indicator was highly style-correlated and saturated. By integrating VWAP-pressure with a macro-conditional USDRUB tilt, the new mechanism shifts toward microstructure-based alpha, which historically provides better diversification and persistent signal quality.

## Insights used
- strategy_mutation
- mechanism_expansion
- mechanism_mutation

## Concrete changes from the parent
1. **Integration of intraday microstructure friction (Close vs VWAP) and macro-regime conditioning.** — Replacing a saturated price-slope indicator with microstructure anomalies (VWAP-pressure) captures execution friction, while USDRUB conditioning adds external regime context, reducing style correlation and improving alpha robustness.
2. **Switch from raw price-slope to rank-based liquid interaction.** — Using RANK() on signal components prevents extreme outliers and ensures compatibility with the long-only book structure, which helps normalize the distribution of ranked names across the 50-name liquidity universe.

