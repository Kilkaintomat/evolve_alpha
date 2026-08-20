# Factor `f682febc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b299648b`; explore=`e37f5e5c`; inspirations=`4e778f3f`, `bee5edcc`

## Why this mutation
I have introduced an asymmetric weighting between overnight and intraday return components to improve information diffusion capture, while simultaneously applying a more responsive 10-day EMA to reduce the lag inherent in the previous 20-day smoothing. This combination addresses the reported high style correlation and stagnating RankIC by favoring faster, more distinct microstructure patterns.

## Insights used
- [policy_bias][fragile][low]: The overnight vs intraday components (log returns) are equally weighted. Test an asymmetric weighting where overnight moves are given more weight, as they reflect structural information diffusion not fully captured by intraday trading.
- [turnover_optimization][rigid][medium]: Factor_autocorr_raw at 0.973 indicates excessive stability. While this lowers transaction costs, the low RankIC (0.029) suggests we are missing faster microstructure opportunities. Reduce the EMA(20) window to 10 or 5 bars.

## Concrete changes from the parent
1. **Implemented asymmetric weighting for intraday vs. overnight return decomposition by assigning a larger coefficient to overnight moves.** — Overnight moves often encapsulate structural information diffusion from news events that is distinct from session momentum. Increasing their weight helps differentiate the signal from standard intraday momentum, theoretically reducing style overlap.
2. **Reduced the final signal EMA smoothing window from 20 bars to 10 bars.** — The previous 20-day smoothing was too slow for the alpha horizon, leading to excessive rank stability and missing faster market adjustments. A 10-day window improves responsiveness to microstructure changes while maintaining sufficient noise reduction.

