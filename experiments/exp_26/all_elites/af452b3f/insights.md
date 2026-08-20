# Factor `af452b3f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3c92e39f`; explore=`d8551ab2`; inspirations=`fc20d929`, `92d5fa2c`

## Why this mutation
I am transforming the high-turnover Kakushadze mechanism into a robust, volume-conditioned microstructure signal by introducing abnormal volume normalization and replacing binary logic with a continuous weighted difference. This stabilizes the factor, aligns it with the observed low information decay, and addresses the excessive turnover identified in the lineage.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover is very high (170.6), leading to a heavy 0.426 regularizer penalty. Mutation should introduce longer decay windows or use TS_MEAN to slow signal volatility.
- [mechanism_design][rigid][high]: The use of GREATER(a, b) creates a binary logic that limits cross-sectional ranking resolution. Replacing this with a continuous weighted average or subtraction would better leverage the rank distribution.
- [strategy_mutation][beneficial][high]: The Rank IC is very low (0.0031). The mechanism should shift from 'Kakushadze' style arbitrary combinations to fundamental price-volume interplay like volume-conditioned reversal or abnormal volume surprises.

## Concrete changes from the parent
1. **Replaced binary logic (categorical comparison) with a continuous, decay-smoothed rank-based difference to increase signal granularity.** — Binary gates collapse distribution resolution and contribute to high churn; continuous differences allow the alpha to map to the full cross-sectional range.
2. **Introduced abnormal volume scaling to filter microstructure signals by conviction.** — Weighting price-based signals by volume surprises ensures that only informationally significant days drive the alpha, reducing noise-induced turnover.
3. **Increased look-back windows for rank-based components to improve signal stability.** — Short-window ranks (e.g., 3-day) are susceptible to microstructure noise; 20-day windows provide a more persistent reflection of momentum/reversal trends.

