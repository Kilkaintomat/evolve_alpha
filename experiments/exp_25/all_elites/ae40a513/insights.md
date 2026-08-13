# Factor `ae40a513` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c01f37c0`; explore=`4d52d89c`; inspirations=`98ee55d0`, `3e6f36fe`

## Why this mutation
The refined signal reduces turnover by switching to RANK and improves responsiveness by tightening the EMA window. By incorporating a VWAP-based microstructure pressure component, we capture liquidity-sensitive inefficiencies that the previous regime-based model overlooked.

## Insights used
- The momentum signal is over-smoothed (EMA 20, EMA 10), leading to high autocorrelation (0.974) and sluggish reactions. Shorten windows or use DELTA-based momentum to capture faster regime pivots.
- Introduce liquidity-adjusted anomalies. The current signal ignores price-volume interaction. Incorporate VWAP-based pressure (VWAP/adj_close) to capture microstructure inefficiencies often present in the MOEX universe.
- ZSCORE applied to an EMA-smoothed macro signal is overly aggressive in removing tail information. Consider using RANK directly on the raw signal to preserve cross-sectional dispersion across the 50-name universe.

## Concrete changes from the parent
1. **Replaced ZSCORE with RANK for cross-sectional signal normalization.** — ZSCORE discards tail information and assumes normality, which often hurts performance in regimes with high kurtosis. RANK preserves the relative ordering, ensuring the long-only book always holds the best-ranked names.
2. **Integrated a VWAP-to-Close ratio as a microstructure pressure component.** — The ratio of price to VWAP captures intraday volume-weighted accumulation or distribution, providing a strong signal for short-term microstructure reversion or trends.
3. **Reduced EMA window to 5 bars for signal smoothing.** — High autocorrelation indicates sluggish signals; shortening the EMA allows the factor to react faster to market regime pivots, improving the information horizon.

