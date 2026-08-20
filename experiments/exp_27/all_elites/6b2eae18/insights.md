# Factor `6b2eae18` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`19fc8e7b`; explore=`e4ce2a54`; inspirations=`6d4d93e4`, `a3f09a09`

## Why this mutation
This mutation balances structural refinement with signal diversification by introducing SignedPower non-linear scaling to emphasize tail risk, and incorporating a macro-contextual USDRUB-trend filter to reduce style correlation. These changes address the identified harmful autocorrelation and improve the beta-neutral book's alpha by explicitly conditioning on exogenous market regimes.

## Insights used
- turnover_optimization
- mechanism_diversification
- parameter_optimization

## Concrete changes from the parent
1. **Introduce SignedPower transformation to non-linearly emphasize signal tails and improve short-leg performance in beta-neutral books.** — By applying non-linear scaling to the final ranking, we force the alpha signal to provide higher differentiation for extreme performers, which helps the beta-neutral book's short leg identify genuine underperformers more effectively.
2. **Incorporate a macro-trend filter (USDRUB return) to condition the signal rank.** — Conditioning the factor on the prevailing trend of the USDRUB exchange rate breaks the correlation with existing style anchors and helps the beta-neutral book remain robust during currency-driven market volatility.

