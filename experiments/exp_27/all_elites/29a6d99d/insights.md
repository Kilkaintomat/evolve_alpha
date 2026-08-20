# Factor `29a6d99d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19fc8e7b`; explore=`2688ab59`; inspirations=`6b29e68d`, `1663a350`

## Why this mutation
The refined factor improves stability by replacing raw volume metrics with a range-normalized flow-exhaustion signal, addressing high signal turnover and poor Martin recency. By incorporating a macro-contextual USDRUB return regressor as a regime-switch filter, we explicitly condition the ranking on currency-driven market instability, directly addressing the identified Martin recency weakness.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is 0.986 and signal turnover is high (25.6), indicating excessive churn.
- [strategy_mutation][beneficial][medium]: Incorporate a macro-contextual filter like USDRUB or BRENT returns to condition the ranking, enhancing the beta-neutral book's alpha.

## Concrete changes from the parent
1. **Implemented a regime-adaptive macro-conditioner using USDRUB returns as a sign-flip multiplier for the alpha signal.** — Conditioning the factor on the prevailing trend of the USDRUB exchange rate allows the model to capture currency-linked systemic risk, mitigating the observed poor Martin ratio recency by suppressing exposure during regime shifts.
2. **Increased signal smoothing by extending the DECAYLINEAR window from 15 to 45 bars.** — Extending the decay horizon directly addresses the excessive autocorrelation and high signal turnover, reducing transaction costs and improving the stability of the beta-neutral book's execution.

