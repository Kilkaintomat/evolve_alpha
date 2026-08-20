# Factor `6fdd571c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`38bba9a5`; explore=`0e003fd8`; inspirations=`d95b3c89`, `617f67dc`

## Why this mutation
I am introducing a multi-scale momentum and liquidity mechanism to address the high decay and turnover observed in the parent. By combining a fast intraday reversal component with a volatility-weighted residual return, I expect to improve the signal-to-noise ratio and stabilize the B2 book performance.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal relies on long-horizon EMAs (40d). The low RankIC (0.0195) and high decay horizon (40.0) suggest slow information leakage. Introduce shorter term microstructure signals (e.g., Amihud or intraday gaps).
- [policy_bias_optimization][beneficial][medium]: The vol_regime (TS_RANK(TS_STD(mkt, 20), 252)) is market-wide and static. Use security-specific volatility scaling (e.g., Parkinson range) to dynamically adjust position weights based on individual asset tail risk.

## Concrete changes from the parent
1. **Introduced a hybrid signal construction using a short-term (5-day) intraday reversal component and a volatility-scaled residual return.** — Moving from a single long-horizon EMA to a multi-scale signal captures both rapid microstructure mean reversion and persistent residual momentum, addressing the decay horizon issues found in the parent.
2. **Replaced market-wide volatility scaling with security-specific Parkinson range volatility scaling.** — Security-specific tail risk capture provides a more granular adjustment for position weights compared to market-wide volatility, which may not capture asset-specific risk spikes.

