# Factor `c9454d72` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8dbbbebb`; explore=`fdca5b97`; inspirations=`5b023ca6`, `856b7297`

## Why this mutation
The mutation shifts from high-turnover price momentum to a liquidity-based microstructure mechanism inspired by Amihud illiquidity and volume-price correlation. By incorporating exogenous volatility proxies and stronger rank-based smoothing, the factor aims to improve signal persistence and lower the turnover penalty which historically hampered previous variants.

## Insights used
- [new_mechanism][beneficial][high]
- [turnover_optimization][rigid][high]
- [performance_gap][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a liquidity-beta trend factor using the product of Amihud illiquidity and volume-price correlation.** — Moving to microstructure-based signals reduces style correlation with legacy momentum-only factors, aligning with the goal of exploring underexplored market anomalies.
2. **Added explicit beta-residualization against the IMOEX market index.** — Improving beta-neutrality directly addresses the gap between fitness and b2_net_pnl, as requested by the performance gap insight.
3. **Replaced short-window smoothing with a 60-day DECAYLINEAR operator.** — Long-memory smoothing increases rank autocorrelation, which helps satisfy the turnover optimization requirement by penalizing frequent churn.

