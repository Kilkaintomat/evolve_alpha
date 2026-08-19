# Factor `11f2a2b7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63cc1482`; explore=`a9afc4a3`; inspirations=`88afc093`, `cf3b6caa`

## Why this mutation
I am replacing the unstable overnight/intraday ratio with a more robust volume-price interplay mechanism, specifically the VWAP-Close divergence, which is a structural indicator of intraday pressure. By incorporating a volatility-normalized denominator and EMA smoothing, I am stabilizing the signal to reduce the high turnover that plagued the parent while maintaining a meaningful information horizon.

## Insights used
- The current signal uses (gap / abs(day_move)) which is highly volatile and unstable.
- Turnover is extremely high (347.9) relative to the 0.944 autocorr.
- The denominator (day_move.abs()) is too small, leading to extreme values during low-volatility sessions.
- Incorporate turnover ratio or Amihud liquidity measure as a filter or multiplier to ensure signal strength is proportional to execution feasibility.

## Concrete changes from the parent
1. **Replaced the volatile overnight gap ratio with a VWAP-Close divergence mechanism normalized by trailing volatility.** — VWAP-Close divergence captures price pressure that is less prone to the overnight-gap spikes seen in the parent, making it more robust for T+1 execution.
2. **Introduced liquidity-adjusted normalization by multiplying the signal by the turnover ratio.** — Scaling by turnover ensures that the signal strength is concentrated in stocks where execution is feasible, aligning with the objective of reducing transaction costs.
3. **Increased EMA smoothing window from 20 to 60 bars.** — A longer smoothing window reduces signal churn, which is critical for reducing the high annual turnover regularizer observed in the parent.

