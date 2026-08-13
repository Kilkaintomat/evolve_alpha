# Factor `039dc79f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e2df3fed`; explore=`3da2e1a0`; inspirations=`704d4035`, `f2e7b58b`

## Why this mutation
This mutation targets excessive turnover and low market-orthogonality by incorporating a microstructure-based liquidity penalty and recalibrating the beta-residual process. By replacing the noisy 20-day volatility with a 60-day decayed measure and adding a dividend-yield component, the signal becomes more robust to regime shifts and benefits from the MOEX-specific dividend seasonality, addressing the harmful Martin ratio.

## Insights used
- [strategy_mutation][harmful][high]: Factor style_max_corr is high (0.896) and signal_turnover_ann is excessive (61.1). Current mechanism is an overly correlated momentum-reversal hybrid. Shift towards path-quality or liquidity-specific signals to reduce crowding.
- [mechanism_expansion][beneficial][medium]: Incorporate dividend momentum or yield-signaling. The current model ignores dividend-seasonality, a structural MOEX anomaly. Use DIV_YIELD relative to historical averages as a new component.
- [strategy_mutation][rigid][medium]: Current residual momentum uses a 252-day beta; this is too slow for the current regime. Switch to 60-day REGBETA to capture transient residual return persistence.

## Concrete changes from the parent
1. **Replaced 252-day beta-residualization with 60-day REGBETA and introduced a dividend yield anomaly component.** — Shortening the beta window improves adaptation to current volatility regimes, while dividend signals provide an independent source of alpha that is structural on the MOEX exchange, reducing correlation with pure momentum.
2. **Introduced a decay-weighted liquidity-adjustment factor based on trading volume and volatility.** — Decreasing signal churn by using longer-window decayed measurements reduces the turnover penalty, which was identified as a major drain on net fitness in previous generations.

