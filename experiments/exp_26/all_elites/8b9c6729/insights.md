# Factor `8b9c6729` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`26a44490`; explore=`f537803a`; inspirations=`3549d991`, `f7a6fb16`

## Why this mutation
This solution transitions from a volatile short-term price-ranking mechanism to a more robust, liquidity-informed microstructure signal. By combining normalized VWAP pressure with turnover-weighted momentum and applying EMA smoothing, we target higher rank stability and better alignment with beta-neutral book performance requirements as highlighted by the program insights.

## Insights used
- The current 5-bar TS_RANK mechanism is too volatile, causing high turnover (200.6) and negative RankIC (-0.0017). Shift towards longer-term windows to stabilize signal decay and reduce turnover costs.
- The factor relies on price alone. Introduce relative volume or price-volume interplay like VWAP-to-close ratio to capture microstructure pressure, which is currently underexploited in the archive.
- High turnover (200.6) significantly impacts the primary fitness (-0.268). Use DECAYLINEAR or EMA smoothing on the factor output to dampen rank changes and lower execution costs.

## Concrete changes from the parent
1. **Replaced the volatile 5-bar TS_RANK with a composite microstructure signal using normalized VWAP pressure and abnormal turnover.** — Normalized VWAP pressure ((c - vwap) / c) identifies intraday execution exhaustion, while abnormal turnover highlights liquidity shifts, providing a more structural, less noisy signal than raw price levels.
2. **Integrated EMA smoothing with a 20-day span to reduce signal churn and execution costs.** — High autocorrelation and turnover metrics in the parent indicated excessive sensitivity to noise; EMA smoothing dampens transient price fluctuations and stabilizes the ranking.

