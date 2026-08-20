# Factor `b51d1b32` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2b706ae9`; explore=`4a5feb5b`; inspirations=`a1ae36e8`, `da075b88`

## Why this mutation
The signal turnover and autocorrelation are high due to overly long decay windows and static liquidity tilting. I introduced an adaptive liquidity weight based on recent turnover shocks and optimized the smoothing window for better recency performance, which directly addresses the poor martin_recency observed in high-churn factors.

## Insights used
- turnover_reduction
- mechanism_expansion
- threshold_tuning

## Concrete changes from the parent
1. **Replaced static Amihud-based liquidity tilting with a 60-day adaptive liquidity-shock multiplier.** — Static scaling fails during regime shifts; using a rolling turnover-shock metric allows the model to dynamically prioritize stocks with high liquidity flow, reducing execution costs for the long-short book.
2. **Implemented overnight-gap reversal component as a distinct signal contributor.** — Overnight price action often contains mean-reverting information not captured by intraday volume-weighted trends; adding this component diversifies the signal source and improves rank_ic consistency.
3. **Adjusted DECAYLINEAR smoothing window from 120 to 45 bars.** — The 120-bar window was too sluggish for the current market environment, causing high signal decay. A 45-bar window balances turnover reduction with enough responsiveness to maintain a positive martin_recency.

