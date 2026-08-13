# Factor `227e3649` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`704d4035`; explore=`a01281c7`; inspirations=`e2df3fed`, `371e8cfc`

## Why this mutation
I am combining the robust momentum structure of the high-fitness parent with the liquidity and microstructure insights from the under-utilized parent. By introducing an order-flow imbalance component and replacing standard deviation with a Parkinson range volatility-dampening mechanism, I aim to improve both the signal's information horizon and its resistance to market noise.

## Insights used
- volatility_scaling (beneficial, medium)
- mechanism_expansion (neutral, medium)
- signal_neutralization (beneficial, high)

## Concrete changes from the parent
1. **Replaced TS_STD(ret, 20) with Parkinson range (high/low) normalization for volatility dampening.** — Parkinson range better captures intraday volatility spikes, helping the signal remain risk-consistent during turbulent periods, improving the information horizon.
2. **Introduced an order-flow imbalance alpha component: (close - low) - (high - close) / (high - low).** — This captures micro-structural sentiment and buying pressure relative to the daily range, providing a distinct, non-correlated source of alpha compared to simple price momentum.
3. **Added pre-ranking beta-neutralization using REGBETA.** — Explicitly neutralizing market beta ensures the factor captures pure idiosyncratic alpha, reducing reliance on overall market direction and improving the long-short book consistency.

