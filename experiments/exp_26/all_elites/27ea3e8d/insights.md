# Factor `27ea3e8d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fc20d929`; explore=`95613b3f`; inspirations=`3c92e39f`, `3fedaf29`

## Why this mutation
This mutation preserves the strong price-volume interaction mechanism (Parent 1) while introducing a more robust volatility-dampening and macro-regime filtering (inspired by Inspiration 1 and 2). By incorporating a Parkinson range-volatility component and USDRUB-trending regime gate, we maintain low turnover while improving the signal quality in volatile regimes.

## Insights used
- strategy_mutation
- mechanism_expansion
- turnover_optimization

## Concrete changes from the parent
1. **Integrated a macro-regime gate based on USDRUB trends and a Parkinson range-volatility component.** — Adding macro-regime awareness improves the factor's adaptivity to changing FX environments, while Parkinson range-volatility provides a more stable volatility proxy than simple STD for regime detection.
2. **Replaced the simplistic vol_damp with a multi-component volatility scaler using Parkinson range metrics and a 40-day EMA smoother.** — This change reduces signal turnover and improves the stability of the ranking, addressing the high signal turnover issue noted in Parent 1 and Parent 2.

