# Factor `62a1979f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`694d2b7c`; explore=`d791ae88`; inspirations=`db959d79`, `33e0d803`

## Why this mutation
This mutation preserves the robust Parkinson-volatility scaling while integrating a macro-contextual regime filter to address style crowding. By conditioning the microstructure alpha on USDRUB trends, we improve the factor's adaptivity across volatility regimes and reduce correlation with standard momentum.

## Insights used
- mechanism_diversification
- liquidity_gate_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a macro-regime filter using USDRUB trailing trends to modulate signal responsiveness.** — By linking signal strength to the USDRUB 60-day trend, the factor automatically de-prioritizes trading when FX-driven shocks inflate volatility, effectively reducing MDD and improving the factor's structural independence from pure equity momentum.
2. **Dampened the liquidity gate using a 120-bar EMA to improve signal stability.** — Replacing the reactive 60-bar vol-mean with a 120-bar EMA provides a smoother liquidity baseline, which reduces the turnover regularizer penalty by preventing unnecessary signal flipping in low-volume windows.

