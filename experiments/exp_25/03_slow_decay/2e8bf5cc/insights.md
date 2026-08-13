# Factor `2e8bf5cc` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`775c3483`; explore=`014ce496`; inspirations=`15b7dd49`, `ac5efc83`

## Why this mutation
This mechanism combines microstructure-based liquidity signals (Amihud) with long-horizon momentum to reduce style correlation while maintaining robust signal persistence. By incorporating volatility-adjusted liquidity and expanding the momentum horizon, we move away from noise-prone short-term price ratios toward regimes that reflect structural information diffusion.

## Insights used
- Introduce overnight returns (open - SHIFT(close, 1)) as a distinct factor leg to contrast with the existing intraday (close - open) return, exploring the overnight anomaly.
- The factor lacks volatility weighting. Multiplying by 1/TS_STD(ret, 20) would improve the Martin ratio by penalizing high-volatility names that contribute to shallow drawdowns.
- Introduce non-momentum mechanisms like Amihud liquidity or Corwin-Schultz spread to lower style competition and improve library independence.

## Concrete changes from the parent
1. **Integrated an Amihud liquidity proxy and overnight-vs-intraday return decomposition.** — Diversifies the mechanism by moving beyond pure momentum into microstructure-sensitive factors, improving independence and reducing style correlation with momentum clones.
2. **Added inverse-volatility weighting via 20-day TS_STD to the final signal.** — Penalizes high-volatility names that cause shallow drawdowns, directly improving the Martin ratio and risk-adjusted performance.
3. **Extended the momentum lookback from 20 to 60 days and applied DECAYLINEAR(60) smoothing.** — Reduces signal churn and turnover regularizer penalties, aligning the signal with slower-moving structural regime shifts rather than ephemeral daily noise.

