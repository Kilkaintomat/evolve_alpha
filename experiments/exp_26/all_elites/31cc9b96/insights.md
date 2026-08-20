# Factor `31cc9b96` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`766924ba`; explore=`0675fa0f`; inspirations=`08b9a653`, `6ac45ba5`

## Why this mutation
The prior strategy relied on high-turnover microstructure components that failed to capture directional alpha. By incorporating a volume-weighted trend and replacing standard smoothing with a more structural decay model, the new factor targets persistent volume-flow patterns while controlling churn.

## Insights used
- strategy_mutation
- mechanism_design
- strategy_mutation

## Concrete changes from the parent
1. **Shifted from price-based microstructure to a volume-weighted alpha mechanism using price-volume correlation and abnormal volume.** — Current microstructure signals (VWAP divergence) are noisy. Volume-price flow indicators like abnormal volume provide better conviction signals for directional alpha.
2. **Replaced standard DECAYLINEAR(20) with a more robust combination of rank-based normalization and longer-horizon smoothing.** — High turnover was the primary failure mode; applying RANK to normalized components before smoothing ensures consistency and reduces the impact of price outliers on the long-short book.

