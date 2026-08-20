# Factor `ee78f95b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`63cc1482`; explore=`cf3b6caa`; inspirations=`88afc093`, `3439c8da`

## Why this mutation
I am replacing the high-churn Corwin-Schultz proxy with an interaction mechanism between abnormal volume and price-VWAP divergence to reduce turnover and increase independence. By smoothing this interaction with a longer-term DECAYLINEAR, I aim to stabilize the signal and capture liquidity-driven price discovery trends.

## Insights used
- The macro-correlation mechanism yields near-zero RankIC (0.0002). Correlation-based signals are often too slow and noisy. Replace the correlation logic with a price-volume interaction mechanism, such as abnormal volume or VWAP-close divergence.
- Signal turnover is excessive (296.8) relative to rank autocorrelation (0.992). The current ZSCORE rank is too jittery for the T+1 execution lag. Implement an EMA smoothing on the final factor to stabilize ranks.
- The 60-bar window for returns and correlation is too long for alpha discovery in the MOEX intraday grid. Shorten the lookback window to 20-30 bars to capture more responsive intraday-scale anomalies.

## Concrete changes from the parent
1. **Implemented an abnormal volume-weighted VWAP divergence factor.** — Replacing static correlation with a microstructure-based price-volume interaction captures institutional liquidity pressure; this mechanism is more robust than macro-correlations for the intraday bar grid.
2. **Replaced short-term EMA with a 60-bar DECAYLINEAR smoothing.** — DECAYLINEAR provides a more stable information decay profile than EMA for the cross-sectional ranking, reducing turnover and improving signal persistence.

