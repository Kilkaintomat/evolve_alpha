# Factor `04eb3115` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3e3d0a24`; explore=`bc3d0f34`; inspirations=`afd52c02`, `22a1711b`

## Why this mutation
Acting on the harmful turnover intensity and style crowding of the parent, I introduced a macro-regime trigger (USDRUB trend) to refine the momentum engine and applied a more aggressive liquidity-norm to the gap component. These changes aim to lower rank autocorrelation while capturing regime-dependent momentum, targeting a reduction in style correlation and an improvement in risk-adjusted returns.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][beneficial][high]
- [regime_adaptation][beneficial][medium]

## Concrete changes from the parent
1. **Integration of a dynamic macro-regime multiplier to condition momentum direction.** — Conditioning the trend signal on the 60-day USDRUB trend aligns momentum with the prevailing FX regime. This captures macro-linked alpha and reduces style crowding by diversifying the mechanism beyond simple time-series momentum.
2. **Extended smoothing windows for gap and trend signals, combined with rank-based liquidity weighting.** — Increasing EMA windows to 60-120 days reduces high-frequency noise and stabilizes rank autocorrelation. Weighting the gap signal by relative liquidity ensures that overnight momentum is prioritized only when supported by high trading volume, effectively lowering the turnover penalty.

