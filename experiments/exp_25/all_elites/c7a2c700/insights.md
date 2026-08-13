# Factor `c7a2c700` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77a86814`; explore=`b5a081c4`; inspirations=`8a49ffde`, `8f448826`

## Why this mutation
I am replacing the noisy short-term price-volume correlation with a beta-residualized mean-reversion signal conditioned by overnight information and liquidity spread. This addresses the high turnover and low RankIC observed in the parent by using a more persistent microstructure signal (mean reversion) and non-linear squashing of gap signals.

## Insights used
- [strategy_mutation]beneficial][high]
- [turnover_optimization]harmful][high]
- [mechanism_expansion]beneficial][high]

## Concrete changes from the parent
1. **Replaced simple price-volume correlation with a beta-residualized mean-reversal mechanism conditioned on overnight gaps.** — Residual return mean-reversion is less sensitive to volume noise than Kakushadze #15, and overnight gaps provide an independent microstructure signal that improves RankIC.
2. **Introduced a non-linear Tanh squashing function to overnight gap signals.** — Squashing prevents large, outlier-driven gaps from dominating the cross-section, reducing signal noise and improving rank stability.
3. **Implemented Corwin-Schultz spread proxy to capture liquidity-based frictions.** — Incorporating high/low price ratios provides a structural liquidity signal that is more robust than raw volume, helping to reduce turnover costs.

