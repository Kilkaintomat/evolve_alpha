# Factor `4823b4ba` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fa32d149`; explore=`14cab0f2`; inspirations=`8fd9a23f`, `8549a8a1`

## Why this mutation
I am shifting the factor towards a higher-frequency, microstructure-focused signal to improve the RankIC and reduce information decay, while maintaining the structural stability gained in recent generations. By introducing an intraday volatility filter and shortening the decay window, I aim to counteract the observed information lag (40 days) and improve recency-weighted metrics.

## Insights used
- [strategy_mutation][beneficial][high]: Factor is overly slow (autocorr 0.978) and suffers from high turnover (signal_turnover_ann 37.4). Shift focus from long-term trend anchors to faster, short-term liquidity-conditioned reversals to lower turnover and improve recency IC.
- [parameter_tuning][rigid][medium]: DECAYLINEAR(raw_signal, 30) is too smooth, causing high information decay (40 bars). Reduce the 30-day window to 10-15 to capture more transient market microstructure alpha before it vanishes.
- [mechanism_design][beneficial][high]: Introduce overnight vs intraday decomposition by using open/close gaps. This provides a clean orthogonal signal to the current return-based reversal, potentially improving the RankICIR.

## Concrete changes from the parent
1. **Shortened the primary signal decay window from 30 to 12 bars and introduced an overnight gap component.** — Reducing the decay window makes the factor more responsive to short-term price shocks, addressing the high information decay observed in the parent. Adding an overnight gap component captures orthogonal sentiment information compared to the existing intraday drift signal.
2. **Replaced the 252-day trend anchor with a volatility-weighted intraday sign consistency metric.** — The 252-day trend was too slow and prone to crowding. A volatility-weighted intraday measure captures the 'quality' of the move, reducing reliance on long-term price levels which have shown poor Martin ratio consistency.

