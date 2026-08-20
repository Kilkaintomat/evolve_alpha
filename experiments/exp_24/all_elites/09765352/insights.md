# Factor `09765352` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9c8944fb`; explore=`7ad2a159`; inspirations=`4331d3d5`, `d751a6fb`

## Why this mutation
I have replaced the high-turnover price momentum signal with a microstructure-focused mechanism that incorporates volume dynamics and price volatility, addressing the high turnover and style overlap noted in the lineage while stabilizing the B2 book performance.

## Insights used
- Factor autocorrelation (0.999) is extremely high, indicating the signal is too slow.
- B2 performance is poor (negative PnL/Sharpe) despite positive rank_ic.
- Introduce a liquidity-interaction term (e.g., volume divided by turnover) to the signal construction.

## Concrete changes from the parent
1. **Replaced price-slope momentum with an intraday liquidity/volatility interaction signal. Specifically, used VWAP divergence scaled by Parkinson range-volatility and volume turnover.** — Moving from pure price-momentum to microstructure-based signals (VWAP + volatility) reduces style correlation and addresses the high turnover/low B2 PnL issue identified in the lineage.
2. **Introduced an exponential moving average (EMA) for signal decay instead of DECAYLINEAR.** — EMA provides a more natural decay profile for microstructure signals, improving the information horizon and reducing the signal churn which previously penalized fitness.

