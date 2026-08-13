# Factor `a166c2c2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6d024b73`; explore=`edcfa87a`; inspirations=`ce84ef55`, `6437c33f`

## Why this mutation
This mutation preserves the microstructure friction analysis (Corwin-Schultz spread) from Parent 2 while addressing the identified turnover and consistency weaknesses. By incorporating a macro-conditioned regime flip and normalizing components with rank-normalization, we target both the high autocorrelation and the inconsistent performance across time blocks.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Introduced a regime-adaptive scaling factor using the sign of the 252-day USDRUB trend.** — This macro-conditioned tilt helps adjust the signal to different currency and market regimes, addressing the poor martin_recency score by providing a structural filter for market conditions.
2. **Applied cross-sectional rank-normalization to individual signal components before combining.** — Rank-normalization mitigates outlier impact and ensures that the combination of spread proxies and trend position is stable, improving the underlying RankIC consistency.
3. **Increased signal smoothing from a 10-bar EMA to a 30-bar DECAYLINEAR.** — Increasing the decay horizon addresses the signal_turnover_ann penalty identified in lineage by reducing noise-driven churn while keeping the signal responsive to structural regime changes.

