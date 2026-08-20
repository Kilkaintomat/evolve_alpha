# Factor `8db5df81` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2f981698`; explore=`9da0a560`; inspirations=`6ce2197e`, `26fc585b`

## Why this mutation
This model integrates long-term price-volume dynamics with macro-conditioning (USDRUB) to avoid style clones and improve persistence. It replaces the brittle, high-turnover exponentiation mechanism with a robust additive blend, incorporating relative volatility scaling to improve signal stability.

## Insights used
- mechanism_mutation
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced non-linear exponentiation with a stable additive blend scaled by macro-context.** — Exponential rank products create high signal churn and extreme skewness. Additive combinations are more stable and facilitate clearer macro-regime interaction.
2. **Integrated macro-conditioned tilt using rolling correlation between price and USDRUB trends.** — Conditioning the factor on the USDRUB trend captures regime-specific stock performance, adding a unique source of alpha beyond pure price-volume signal.
3. **Applied cross-sectional ZSCORE after smoothing to normalize signal impact across volatility regimes.** — Volatility normalization prevents high-volatility assets from dominating the cross-section, reducing MDD and improving rank consistency.

