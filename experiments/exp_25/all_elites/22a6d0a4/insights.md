# Factor `22a6d0a4` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`268c61e7`; explore=`3f6970d7`; inspirations=`011484b2`, `1d57894b`

## Why this mutation
I have replaced the static mean absolute deviation of price with a multi-component microstructure signal that captures price-volume divergence and volatility-adjusted momentum. By incorporating Parkinson range volatility and volume-weighted return pressure, this mechanism reduces style correlation and increases responsiveness to order flow, directly addressing the high autocorrelation observed in the parent.

## Insights used
- The factor relies on price levels (close), which lack scale invariance. Replace 'close' with 'adj_close' and normalize by 'vwap' or 'open' to capture relative price strength rather than nominal level effects.
- Introduce 'Parkinson range' (high/low) to capture volatility-based anomalies, which are less crowded than absolute price deviations.
- The RankICIR (0.064) is low. Introduce an interaction with 'mkt_ret' or 'usdrub' to capture regime-dependent behavior, as current static mean-reversion is suboptimal for varying market conditions.

## Concrete changes from the parent
1. **Implemented a Parkinson volatility-based regime filter and price-volume divergence measure to replace nominal price-level statistics.** — Moving from nominal price windows to relative microstructure metrics provides better scale invariance and captures institutional flow pressure, reducing the crowding seen in simple momentum or volatility styles.
2. **Added a regime-dependent interaction term using USDRUB as a macro-conditioning factor for the cross-sectional signal.** — Integrating exogenous macro factors like USDRUB helps the signal adapt to different market volatility regimes, improving RankICIR and reducing reliance on static price behavior.

