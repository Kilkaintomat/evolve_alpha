# Factor `b2716940` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`547c4334`; explore=`7b4423d1`; inspirations=`8253c0c7`, `f8f1f15c`

## Why this mutation
I replaced the noisy microstructure gap signal with a robust volume-weighted divergence factor (VWAP/close) to target institutional execution frictions, and integrated a macro-regime switch based on RUONIA to stabilize the alpha in varying interest rate environments. This shift addresses the high style correlation and excessive turnover inherent in the previous microstructure-only approach.

## Insights used
- The current microstructure logic (gap/range_vol) is ineffective. Replace it with a cross-sectional lead-lag factor using IMIN/IMAX or relative turnover shifts against IMOEX to reduce correlation with existing styles.
- Introduce a volume-weighted anomaly, such as VWAP-deviation (VWAP/close - 1), to capture institutional liquidity pressure instead of gaps.
- Incorporate a regime-switching bias based on RUONIA or USDRUB trends to improve selection-series robustness.

## Concrete changes from the parent
1. **Replaced short-term price-gap signals with a VWAP-to-close divergence measure.** — VWAP divergence captures institutional execution pressure and liquidity-driven price drift more consistently than overnight gaps, which are often sources of noise; this change targets real microstructure frictions.
2. **Integrated a RUONIA-based regime multiplier to modulate factor exposure.** — Conditioning the factor on interest rate environments (via RUONIA trends) helps normalize the alpha performance across different macro regimes, reducing the dispersion penalty and improving the Martin ratio.
3. **Reduced decay-based signal smoothing window and switched to rank-based interaction.** — Previous models were overly smoothed (120 bars), causing signal lag. Reducing the window combined with rank-based operations improves signal freshness (RankIC persistence) while respecting the turnover budget.

