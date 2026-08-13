# Factor `41ccc25c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0cdffd80`; explore=`9e59c094`; inspirations=`d6dca84c`, `fa22de3e`

## Why this mutation
I am combining the structural robustness of the price-volume correlation mechanism with a continuous liquidity-adjusted anomaly signal. By replacing binary boolean filters with continuous Z-scored differences and adding beta-neutralization, I expect to improve RankIC volatility and reduce turnover-related performance drag.

## Insights used
- mechanism_design
- policy_bias
- strategy_mutation

## Concrete changes from the parent
1. **Replaced binary boolean ranking with a continuous Z-scored difference metric.** — Binary signals often generate excessive turnover and lose tail information; a continuous Z-score captures the magnitude of the signal, which is critical for long-only book construction.
2. **Incorporated explicit market-neutralization using REGBETA.** — Directly subtracting the beta-residual component addresses the negative beta-neutral Sharpe ratio observed in the parent, ensuring the factor focuses on idiosyncratic alpha.
3. **Reduced window sizes for microstructure sensitivity and applied EMA smoothing.** — Shorter windows capture ephemeral liquidity shocks more accurately, while EMA smoothing prevents excessive signal churn.

