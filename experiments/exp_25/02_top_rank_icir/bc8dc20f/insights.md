# Factor `bc8dc20f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`baf48999`; explore=`5625b1f8`; inspirations=`8253c0c7`, `fcb9c4cf`

## Why this mutation
The mutation shifts from high-turnover, short-horizon reversal to a liquidity-aware price-volume interaction model. By replacing binary price indicators with a continuous turnover-weighted price momentum signal over a 60-bar window, we improve signal stability, reduce churn, and exploit microstructure frictions as suggested by the program insights.

## Insights used
- The 6-bar window is too short, causing high turnover (114.4) and negative fitness due to turnover regularizer. Increase lookback window to 20-60 bars to reduce churn and improve signal stability.
- Introduce liquidity proxies like Amihud illiquidity or Parkinson range volatility to exploit microstructure anomalies.
- The use of GREATER(c-pc, 0) is a binary classification. Use a continuous ZSCORE or scaling of the difference (c-pc) to retain cross-sectional dispersion magnitude instead of clipping to 0/1.

## Concrete changes from the parent
1. **Replaced binary price-change indicators with a continuous ZSCORE-normalized momentum signal over an extended 60-bar window.** — Binary thresholds destroy cross-sectional dispersion; extending the window reduces signal noise and turnover, aligning the factor with longer-term market regimes.
2. **Incorporated a liquidity-adjusted volume-price interaction term (VWAP vs Close) to capture microstructure frictions.** — VWAP provides a consistent benchmark for execution quality; price divergence from VWAP signals mean-reversion potential, adding a robust, non-momentum alpha component.

