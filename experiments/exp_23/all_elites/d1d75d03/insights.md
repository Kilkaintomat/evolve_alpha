# Factor `d1d75d03` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a872e1c4`; explore=`9115298b`; inspirations=`da5d1f4b`, `3b8036a4`

## Why this mutation
The model was suffering from excessive turnover and a high-autocorrelation, slow signal. I replaced the redundant momentum decay with a volume-weighted price acceleration factor to capture institutional flow and pivoted to a more robust, shorter-window volatility adjustment to fix the poor martin_recency.

## Insights used
- High factor_autocorr_raw (0.946) indicates a very slow signal. While stable, it causes high signal_turnover_ann (51.6). Mutate by increasing the decay rate or adding a faster component to improve responsiveness.
- Introduce a 'volume-weighted price acceleration' factor: compare VWAP move vs closing price move to detect institutional accumulation/distribution patterns currently not captured in momentum/volume flows.
- The Parkinson-based regime gate (vol_proxy) shows poor martin_recency (-4.55). The drawdown is excessive (0.406). Replace with a more responsive volatility-adjusted volatility (e.g., realized vol over 5-day window).

## Concrete changes from the parent
1. **Replaced the reliance on 60-day decay momentum with a 5-day volume-weighted VWAP acceleration signal.** — Moving from long-term momentum to short-term volume-price divergence signals reduces autocorrelation and better aligns with institutional flow dynamics, improving responsiveness to alpha decay.
2. **Swapped the Parkinson-based regime gate for a 5-day realized volatility adjustment.** — Replacing the slow, smoothed Parkinson volatility with a responsive 5-day realized volatility gate allows the system to de-risk more quickly during market sell-offs, improving the martin_recency metric.

