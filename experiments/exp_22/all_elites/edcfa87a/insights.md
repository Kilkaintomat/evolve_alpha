# Factor `edcfa87a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0cdffd80`; explore=`9f790892`; inspirations=`d6dca84c`, `fa22de3e`

## Why this mutation
I am introducing a Corwin-Schultz spread proxy to replace volume-only signals, which targets a more stable microstructure anomaly. Simultaneously, I am reducing the EMA decay window to 10 bars to improve agility and reduce the autocorrelation that was identified as a source of drag on fitness.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced abnormal volume with a Corwin-Schultz spread proxy for microstructure analysis.** — Volume-based signals are prone to crowding and residual noise; the spread proxy offers a more direct measure of liquidity-related price impact, which historically shows better residual return consistency.
2. **Reduced EMA smoothing window from 20 to 10 bars.** — High factor autocorrelation (0.972) indicates the signal is too sluggish, leading to delayed reactions and excessive turnover penalties; sharpening the response window increases agility without sacrificing too much signal quality.

