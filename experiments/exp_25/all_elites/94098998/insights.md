# Factor `94098998` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`79e71138`; explore=`19693515`; inspirations=`deddb5cc`, `cffca043`

## Why this mutation
This model synthesizes microstructure-aware volatility (TrueRange expansion) with liquidity-weighted price momentum to capture both risk-premia and trend persistence. By replacing the overly-persistent 12-bar window with a 60-bar structure and applying cross-sectional Z-scoring, we balance turnover regularizers with predictive signal decay.

## Insights used
- The current factor uses TrueRange-based volatility, but it lacks directional bias. Introduce a term that interacts this volatility with relative price levels (e.g., VWAP vs Close) to capture mean-reversion or momentum.
- Introduce a cross-sectional ZSCORE to normalize the factor rankings, as currently the raw TS_MEAN output may suffer from scale dispersion across different security types.
- The lookback window of 12 is too short for capturing robust volatility patterns. Increasing this to 20 or 60 would improve signal stability and reduce the high factor_autocorr_raw (0.999).

## Concrete changes from the parent
1. **Integrated an interaction term between TrueRange volatility and the vwap-close price gap.** — TrueRange alone lacks directional bias. Multiplying volatility by the vwap-close gap allows the factor to distinguish between high-volatility moves that are 'noise' versus those that are 'directional information', improving the signal-to-noise ratio.
2. **Increased lookback windows from 12 to 60 and applied cross-sectional ZSCORE normalization.** — Extending the window reduces signal noise and improves stability, while ZSCORE prevents scale dispersion across the cross-section, ensuring the factor remains robust to outlier values in liquid vs illiquid stocks.

