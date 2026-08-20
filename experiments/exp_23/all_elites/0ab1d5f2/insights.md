# Factor `0ab1d5f2` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1a05e225`; explore=`bb7e2cd9`; inspirations=`65992e8d`, `427f02d5`

## Why this mutation
The existing factor suffers from excessive turnover and high correlation to market beta, failing to isolate residual alpha. By incorporating VWAP-relative pressure, market-residualization, and long-term liquidity normalization, this design pivots to an idiosyncratic, microstructure-based mechanism that prioritizes stable, persistent alpha over noisy volume-delta correlations.

## Insights used
- mechanism_mutation
- beta_neutrality
- parameter_tuning

## Concrete changes from the parent
1. **Implemented VWAP-relative price pressure and residualized against market returns.** — Replacing simple volume-delta correlations with (close - vwap) captures institutional participation pressure, while REGBETA residualization converts a market-proxied signal into one measuring relative asset strength, effectively reducing the negative beta-neutral PnL.
2. **Normalized volume signals using turnover ratio and extended signal smoothing.** — Using volume-to-shares-outstanding rather than log-volume normalizes liquidity across market caps, while extending the decay horizon from 6 to 30 bars directly addresses the high signal churn (signal_turnover_ann > 100) identified in the lineage.

