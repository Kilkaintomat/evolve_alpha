# Factor `e0f23530` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e1211560`; explore=`511177cb`; inspirations=`7d7e9a87`, `70c673df`

## Why this mutation
This mutation preserves the robust volume-price interplay from Parent 2 while diversifying the signal with a dividend yield component to reduce style correlation. By incorporating cross-sectional turnover and dividend yields, we address the harmful style-crowding of pure momentum models and improve consistency.

## Insights used
- strategy_mutation
- turnover_optimization
- policy_bias_optimization

## Concrete changes from the parent
1. **Integrated cross-sectional dividend yield into the signal generation process.** — Dividend yield provides a structural, low-turnover anchor that behaves differently from price-based momentum. This diversification reduces style correlation with existing momentum-heavy archive members.
2. **Adjusted the EMA smoothing window to 10 bars and added volatility normalization.** — Shortening the window improves RankIC sensitivity to recent information, while volatility-scaling (divide by TS_STD) standardizes the signal across varying market regimes to stabilize performance and improve Martin ratio consistency.

