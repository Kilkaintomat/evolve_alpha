# Factor `dd262582` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6fd08d88`; explore=`4d0098c4`; inspirations=`f2d19a4d`, `898cdadf`

## Why this mutation
The current mechanism suffers from high turnover and instability. I introduced a robust path-quality filter based on return volatility ranks and optimized the momentum decay to align with the information horizon, effectively dampening noise and improving signal persistence.

## Insights used
- The macro regime adjustment (regime_adj) is highly volatile due to 60-day rolling std, causing high turnover (signal_turnover_ann = 71.8). Replace with a slower, rank-based regime filter to stabilize turnover.
- Introduce a path-quality filter using TS_RANK(120) of return volatility. Stocks with stable, non-lottery price paths often outperform in long-only books, improving the sortino ratio.
- Momentum uses DECAYLINEAR(120), but ic_decay_horizon_raw is 40.0. The mechanism is over-smoothing. Reduce the momentum decay window to 40-60 range to better match the information decay horizon.

## Concrete changes from the parent
1. **Replaced the 60-day rolling standard deviation regime filter with a smoother cross-sectional rank-based adjustment.** — Rolling standard deviation creates erratic signal shifts during market shocks; rank-based scaling normalizes the regime impact cross-sectionally, stabilizing turnover without losing macro sensitivity.
2. **Optimized momentum decay horizon and added a path-quality filter based on trailing volatility ranks.** — Matching the momentum decay (60 days) to the information horizon reduces lag-induced churn, while filtering for low-volatility price paths improves long-only book stability and sortino.

