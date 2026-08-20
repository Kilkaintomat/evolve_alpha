# Factor `04b08d0c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`975c4f25`; explore=`5057e72c`; inspirations=`9da8676b`, `cffca043`

## Why this mutation
I am introducing a cross-sectional liquidity-weighted microstructure signal that combines overnight gaps with intraday price-VWAP divergence. By replacing the rigid global EMAs and additive Z-score combinations with a rank-based weighting and non-linear abnormal volume scaling, I address the high-turnover penalties and low RankIC issues identified in the lineage.

## Insights used
- The factor relies on price-VWAP and overnight gaps. Integrate Amihud or Corwin-Schultz liquidity spreads to capture microstructure frictions, as current rank_ic (0.0009) indicates low predictive power.
- Abnormal volume (v / TS_MEAN(v, 60)) is prone to spikes. Apply a cap (e.g., CLIP) to reduce the effect of outliers on the cross-sectional ranking.
- Additive fusion of ZSCORE(price_pressure) + ZSCORE(gap) + ZSCORE(abnormal_vol) equally weights components. Use a weighted sum based on rolling IC contribution to improve fitness_core.

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned microstructure signal using rank-normalized abnormal volume as a multiplier for price-pressure metrics.** — This replaces the simple additive Z-score fusion with a multiplicative, liquidity-aware model, ensuring that price-based signals only gain weight when accompanied by significant trading activity.
2. **Added a clipping mechanism to the abnormal volume calculation and reduced smoothing window.** — Capping volume spikes prevents liquidity outliers from dominating the cross-sectional ranking, while a shorter decay window improves signal responsiveness and RankIC.

