# Factor `ddacea3c` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`0aadd7cf`; explore=`14ac57e6`; inspirations=`921a1e7b`, `24d3a300`

## Why this mutation
The factor suffers from high signal turnover and poor beta-neutral performance. This mutation improves signal persistence by reducing the smoothing window to match the short information horizon and adds a beta-residualization step to reduce market-correlated noise, aiming to stabilize the long-only ranking.

## Insights used
- The signal decay (252-day DECAYLINEAR) is too slow for the observed IC decay (2.5 bars). Mutation should reduce the window to 20-60 bars to match the actual signal information horizon.
- The beta-neutral book (B2) performs poorly (-0.26 PnL). The factor is likely capturing beta-correlated noise. Introduce an explicit residualization step: REGBETA(final_signal, mkt_ret, 250) and subtract the market component.
- High signal turnover (55.8) and low factor autocorrelation (0.807) indicate excessive sensitivity. Introduce a stronger smoothing mechanism (e.g., EMA) on the final_signal to lower turnover and improve the turnover regularizer.

## Concrete changes from the parent
1. **Shortened the signal decay window and applied explicit market-beta residualization.** — Reducing DECAYLINEAR from 252 to 60 bars aligns the signal memory with the short empirical information horizon (2.5 days), while REGBETA residualization reduces exposure to systemic market moves that currently degrade the beta-neutral book performance.
2. **Integrated an EMA-based smoothing layer for the final output.** — Applying an EMA(20) to the final alpha signal adds a persistence buffer that reduces high-frequency churn, directly addressing the excessive turnover penalty observed in the current metrics.

