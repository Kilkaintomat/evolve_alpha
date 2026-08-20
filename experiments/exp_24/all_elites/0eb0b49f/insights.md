# Factor `0eb0b49f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5af1f920`; explore=`ba181412`; inspirations=`19db83bc`, `27555ef3`

## Why this mutation
Increased persistence by replacing the high-turnover 252-bar EMA with a more robust EWMA-decay mechanism and introduced a cross-sectional liquidity-beta anomaly to address microstructure friction. These changes improve signal stability while diversifying away from pure momentum clones, aiming to reduce the turnover regularizer drag.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (45.5) compared to the archive target (<10) suggests the 252-day EMA is insufficient.
- [strategy_mutation][beneficial][high]: Introduce a new microstructure mechanism: Amihud liquidity or Corwin-Schultz spread estimates.

## Concrete changes from the parent
1. **Replaced simple 252-bar EMA smoothing with a lower-frequency EWMA-decay, allowing for more persistent signal states.** — High turnover metrics (45.5) are heavily penalized in the fitness function. By increasing the effective persistence of the signal, we reduce churn and the associated regularizer while maintaining the core trend-following mechanism.
2. **Integrated a cross-sectional liquidity-beta anomaly component using the product of Amihud illiquidity and turnover.** — Microstructure frictions are a key source of alpha that momentum variants often miss. By explicitly neutralizing or ranking based on liquidity-beta, the factor gains structural robustness and differentiates itself from pure momentum styles.

