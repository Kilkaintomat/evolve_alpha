# Factor `912df488` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3ee71a4b`; explore=`8686e5da`; inspirations=`81ec65e2`, `e8386fe8`

## Why this mutation
The previous lineage suffered from additive signal saturation and poor turnover control. This approach replaces the additive Z-score structure with a non-linear interaction between volatility-adjusted returns and volume-weighted price pressure, significantly reducing noise and improving decay horizon while maintaining beta-neutrality.

## Insights used
- turnover_optimization
- feature_engineering
- alpha_interaction

## Concrete changes from the parent
1. **Replaced additive Z-score signal construction with multiplicative interaction between volatility-adjusted returns and volume-pressure.** — Additive combinations often wash out signals and amplify noise. Multiplicative interaction forces the factor to only take high-conviction positions where both price momentum and volume flow align.
2. **Implemented volume-weighted average price (VWAP) pressure as a core microstructure signal.** — Comparing price to VWAP captures intra-day exhaustion or aggressive institutional buying, which provides a more robust signal than raw price-range statistics.
3. **Introduced a 15-bar EMA for temporal smoothing.** — Prior factors used 40-60 bar windows which created extreme lag. A 15-bar window balances responsiveness to information with stable turnover, better aligning with the optimal information decay horizon.

