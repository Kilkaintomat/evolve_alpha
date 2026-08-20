# Factor `daebda2b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`bb524b06`; explore=`8b9d3c7a`; inspirations=`cf3d1828`, `77afc7ee`

## Why this mutation
Combining high-frequency microstructure intuition with structural trend persistence to address excessive turnover and short decay horizons identified in Parent 2. By replacing the noisy price-gap reversals with a liquidity-normalized trend signal and smoothing, we aim to lower turnover while preserving the unique structural alpha.

## Insights used
- The current signal turnover (72.0) is excessive, severely penalizing fitness. Increase the DECAYLINEAR window from 60 to 120-150 to reduce signal churn and lower turnover regularizer impact.
- The factor has an extremely short ic_decay_horizon_raw (1.9 bars), indicating a very fast signal that fails to survive transaction costs associated with daily rebalancing.
- Factor_autocorr_raw is 0.156, reflecting high volatility in rankings. Applying a time-series smoothing (e.g., SMA_CN or EMA) on the final ranking could reduce turnover and improve net Sharpe.

## Concrete changes from the parent
1. **Transitioned from high-churn intraday price gaps to a medium-term trend signal normalized by relative volatility.** — High churn (turnover) and short IC decay are linked to the fast-frequency price-gap reversals; shifting to a trend-focused signal increases persistence and aligns with structural market dynamics.
2. **Increased signal smoothing window to 120 days using DECAYLINEAR.** — Expanding the decay window lowers the signal turnover regularizer impact and forces the selection process to favor long-standing trends over transient noise.

