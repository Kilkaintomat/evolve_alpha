# Factor `1959a666` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1749b4cc`; explore=`8db5df81`; inspirations=`def4d358`, `5fc6066c`

## Why this mutation
I am combining the microstructure-based gap-range signal from the first parent with the macro-conditioning mechanism (USDRUB beta) from the second. By integrating a volatility-based lottery penalty, I expect to reduce drawdown-sensitivity while improving the cross-sectional ranking stability over the previously noisy high-turnover signals.

## Insights used
- strategy_mutation
- mechanism_expansion
- policy_bias

## Concrete changes from the parent
1. **Integrated non-linear macro regime filtering by interacting microstructure indicators with the sign of FX-beta.** — Conditioning momentum on currency sensitivities helps isolate regime-specific performance; this reduces the impact of noise and improves RankIC stability, as seen in the effectiveness of USDRUB correlation filtering.
2. **Added a volatility-based lottery penalty using Parkinson range volatility as a proxy for liquidity risk.** — Integrating risk-based constraints (penalizing high-volatility, low-quality names) directly in the ranking objective helps mitigate the lottery-effect drawdowns identified in program metrics.

