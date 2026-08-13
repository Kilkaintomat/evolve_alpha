# Factor `b0e68655` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3c92e39f`; explore=`b641fbef`; inspirations=`fc20d929`, `d8551ab2`

## Why this mutation
This evolution enhances signal persistence by replacing high-frequency noise with structured liquidity-conditioned alpha and regime-aware scaling. By integrating Amihud illiquidity to gate intraday pressure and employing a USDRUB-trend regime switch, the factor addresses the volatility and turnover issues observed in the lineage, targeting both consistent performance and lower churn.

## Insights used
- The signal turnover (21.4) is too high relative to the alpha decay (40 bars). The EMA smoothing window should be increased or the signal components clipped to reduce churn.
- Incorporate microstructure liquidity proxies like Amihud or Corwin-Schultz spread instead of just EMA(volume). Volume-weighted price pressure is currently noisy; conditioning on liquidity may stabilize the rank IC.
- Martin_recency is -0.250, indicating inconsistent performance over time. Introduce regime-switching logic by multiplying the signal by the recent trend of USDRUB or Brent to adapt to macro environments.

## Concrete changes from the parent
1. **Implemented a liquidity-gated reversal mechanism using Amihud-style (absolute return/volume) residuals.** — Conditioning the intraday price pressure (Close/VWAP) on a liquidity proxy prevents high-impact, low-liquidity spikes from dominating the ranking, improving the RankIC and stability.
2. **Added a USDRUB-based macro regime-switching multiplier.** — Scaling the signal by moving trends in USDRUB helps the factor adapt to macro-driven market regimes, improving the consistency of performance across different market periods (addressing Martin_recency).
3. **Consolidated normalization to a final single-pass ZSCORE.** — Removing intermediate redundant ZSCORE calls prevents information loss, preserving higher signal intensity and cleaner cross-sectional ranking.

