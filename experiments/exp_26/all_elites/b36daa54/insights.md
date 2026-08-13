# Factor `b36daa54` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b641fbef`; explore=`fc20d929`; inspirations=`3c92e39f`, `3d467cee`

## Why this mutation
The refined strategy maintains the robust overnight/intraday gap mechanism while introducing an Amihud-based liquidity filter to address the high-turnover regularizer and stabilize IC decay. By conditioning the signal on microstructure liquidity, we aim to filter out noise in low-conviction regimes and improve the beta-agnostic net PnL.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity metric as a conviction gate, scaling the raw signal by the inverse of the rolling 60-day price-to-volume impact ratio.** — This change adds a microstructure-based filter to suppress low-conviction signals in illiquid names, which directly addresses the turnover_reg penalty identified in the lineage.
2. **Simplified signal normalization to a single final cross-sectional ZSCORE to preserve signal intensity.** — Redundant normalization steps (like multiple ZSCORE calls) can compress the distribution and wash out alpha signal; a single standardizing step at the end is statistically cleaner for the ranker.

