# Factor `9d9b51f8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3513d9ee`; explore=`6c99b1f0`; inspirations=`8a90f8b8`, `33e19dc7`

## Why this mutation
The current signal suffers from high turnover and poor beta-neutral performance. I introduced a beta-residual correction using REGBETA to isolate alpha from market exposure and added DECAYLINEAR smoothing to explicitly penalize high-churn, noisy signals, moving toward the required turnover targets while preserving the microstructure anomaly.

## Insights used
- High signal turnover (48.4) compared to the 0.944 autocorrelation suggests excessive sensitivity to intraday noise. Replace the raw-signal summation with a DECAYLINEAR to smooth the entry/exit points.
- The negative b2_net_pnl suggests the factor performs poorly in market-neutral settings. Introduce a beta-residual correction using REGBETA(c, mkt_ret, 252) to isolate alpha from index exposure.
- The factor relies on raw prices; these often contain structural drift. Use daily returns (ret) for all components instead of raw levels to ensure stationarity across different price scales.

## Concrete changes from the parent
1. **Implemented a beta-residual correction by regressing stock returns against the market return over a 252-day window.** — This isolates the stock-specific alpha from index beta exposure, which is critical for improving the B2 beta-neutral book performance, as evidenced by the negative historical B2 PnL.
2. **Transitioned from raw price levels to daily returns and used DECAYLINEAR to smooth the signal.** — Using returns ensures stationarity, preventing drift from price scales, while DECAYLINEAR addresses the high-turnover problem by providing a more stable, information-decay-aware weighting of historical signals.

