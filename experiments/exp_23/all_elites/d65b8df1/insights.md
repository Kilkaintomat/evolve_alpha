# Factor `d65b8df1` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`fdd691d9`; explore=`9333400d`; inspirations=`342dcb53`, `d30d3a36`

## Why this mutation
The signal autocorrelation (0.771) is too low, and the high turnover (93.7) indicates excessive sensitivity. By increasing the smoothing window to 90 days and integrating idiosyncratic residual returns, we aim to stabilize the ranking and reduce transaction cost drag, directly addressing the turnover_reg and signal_turnover_ann metrics.

## Insights used
- [strategy_mutation][beneficial][high]: Factor churn is too high (signal_turnover_ann=93.7). Current EMA window (20) for price/vwap pressure is insufficient to stabilize ranks. Increase EMA window to 60-120 to improve factor_autocorr_raw.
- [policy_bias][harmful][high]: Current turnover regularization (0.234) is high due to daily re-ranking. Implement a decay-based inertia term or rank-based smoothing to reduce daily signal volatility and lower turnover_reg.
- [strategy_mutation][fragile][high]: The current alpha fails specifically in beta-neutral conditions (B2 Net PnL -0.21). Add a market-beta residualization step (REGBETA(ret, mkt_ret, 252)) to isolate idiosyncratic alpha from index moves.

## Concrete changes from the parent
1. **Increased the smoothing window of the microstructure signal from 20 to 90 days using DECAYLINEAR.** — This increases signal persistence and lowers daily rank churn, directly reducing the turnover regularizer (turnover_reg) and improving signal stability in the long-only book.
2. **Introduced market-beta residualization using a 252-day REGBETA estimation window.** — Residualizing against the market return isolates stock-specific idiosyncratic performance, which improves beta-neutral book performance (b2_net_pnl) and helps the factor survive across different market regimes.

