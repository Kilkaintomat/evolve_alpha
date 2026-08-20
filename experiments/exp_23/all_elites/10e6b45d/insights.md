# Factor `10e6b45d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9dd4cdee`; explore=`7e87178e`; inspirations=`154f88b9`, `9c95a0e5`

## Why this mutation
The existing factor suffers from excessive persistence and poor tail performance (negative martin_recency). I am introducing a faster, responsiveness-focused component and a beta-neutralization layer to improve RankICIR and reduce reliance on momentum style correlations.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive persistence (factor_autocorr_raw=0.999). Introduce a faster component like 5-day return reversal or volume-weighted signals to reduce autocorrelation and improve rank_icir.
- [strategy_mutation][harmful][high]: The beta-neutral book B2 underperforms (b2_net_pnl=-0.011). Explicitly subtract market beta using REGBETA(ret, mkt_ret, 252) to isolate alpha and improve beta-neutral performance.
- [strategy_mutation][beneficial][high]: Explore overnight returns (Open/Close gap) as a new mechanism. Daily price-to-vwap is saturated; intraday/overnight decomposition is an underexplored path for MOEX data.

## Concrete changes from the parent
1. **Implemented a multi-horizon signal blend by combining a 10-day overnight gap with a 60-day trend.** — Decoupling the signal into short-term (gap) and long-term (trend) components reduces autocorrelation by introducing higher-frequency information, directly addressing the persistence issue.
2. **Integrated explicit beta-neutralization for idiosyncratic alpha isolation.** — Subtracting beta-weighted market returns forces the factor to focus on stock-specific alpha, which should improve the B2 beta-neutral book performance.

