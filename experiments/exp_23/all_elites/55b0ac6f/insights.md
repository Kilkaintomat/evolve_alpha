# Factor `55b0ac6f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`573b613d`; explore=`4f3e6241`; inspirations=`bae4adfc`, `0b4d1f2d`

## Why this mutation
I am refining the momentum mechanism by incorporating a short-term mean-reversion component to address stagnant performance consistency, while simultaneously softening the liquidity gate to improve signal coverage and reduce sensitivity to turnover-based churn. This balanced approach targets the identified 'martin_recency' and 'turnover' weaknesses while leveraging the proven regime-damping architecture.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][fragile][low]
- [logic_refinement][beneficial][medium]

## Concrete changes from the parent
1. **Integration of a short-term mean-reversion component (5-day return reversal) to complement the 60-day residual momentum.** — Adding a faster mean-reversion signal helps capture transient price inefficiencies and improves recent performance (martin_recency) that the slower 60-day momentum misses.
2. **Soften the Amihud liquidity gate by reducing the sigmoid activation exponent from 12.0 to 8.0.** — The previous 12.0 exponent was overly aggressive, creating high turnover and potentially excluding viable names during liquidity fluctuations; a softer gate balances signal quality with coverage.
3. **Apply regime-damping gates to internal components instead of a final global scalar.** — Applying the regime filter component-wise allows the model to selectively dampen unstable signals (like high-volatility momentum) without fully suppressing more robust ones, preserving information flow.

