# Factor `b93973d2` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7e8ae30a`; explore=`3c0083b5`; inspirations=`7103582c`, `7f0cba76`

## Why this mutation
I am combining the structural momentum from the parent mechanism with volatility-adjusted liquidity flows to increase signal independence. By incorporating Parkinson range volatility and a multi-scale trend component, I aim to improve the Martin ratio and stabilize ranking, addressing the inconsistency observed in historical drawdowns.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][beneficial][medium]
- [turnover_regularization][fragile][medium]

## Concrete changes from the parent
1. **Integrated Parkinson volatility (log(H/L)^2) for adaptive scaling.** — Volatility-adjustment via the Parkinson range provides a more stable, structural view of intraday dispersion than simple return standards, helping the model adapt to regime changes and reducing drawdown sensitivity.
2. **Transitioned to a multi-scale trend component (combining fast and slow decay).** — Combining different time scales (e.g., 20 and 60 days) captures both short-term tactical information and persistent long-term trends, addressing the rigidity of the single 30-day window.

