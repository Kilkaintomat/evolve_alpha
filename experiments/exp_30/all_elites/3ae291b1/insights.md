# Factor `3ae291b1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`46a6932f`; explore=`a372184d`; inspirations=`51d9f814`, `24897946`

## Why this mutation
Combining volume-based liquidity filtering with a longer-term decay function to address the excessive turnover noted in lineage insights. By incorporating Parkinson range normalization, the mechanism becomes less sensitive to intraday noise and more focused on structural liquidity regimes.

## Insights used
- The current signal has excessive turnover (1726.0) causing a high turnover penalty (4.315). Replace the short-term 5-bar TS_MIN with a longer window or decay function to reduce churn and improve net PnL.
- The factor relies on raw low-to-close proximity, which is noisy at hourly intervals. Incorporate volume-based normalization or VWAP-to-close spreads to improve signal robustness and reduce sensitivity to microstructure noise.
- The factor autocorr (0.654) indicates a fast-decaying signal. Apply a time-series decay filter (e.g., DECAYLINEAR) to the raw output to stabilize the ranking and reduce execution costs.

## Concrete changes from the parent
1. **Implemented a multi-stage liquidity filter combining Parkinson vol range with abnormal volume.** — This reduces noise from raw price levels (low-to-close) by weighting the reversal signal by intraday volatility and liquidity shocks, making the mechanism more robust to microstructure noise.
2. **Replaced the short-term 5-bar window with a 60-bar DECAYLINEAR smoothing filter.** — Extending the signal persistence reduces daily ranking churn and the associated turnover penalty, directly addressing the high turnover observed in the lineage.

