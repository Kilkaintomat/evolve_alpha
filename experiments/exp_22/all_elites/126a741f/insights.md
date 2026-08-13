# Factor `126a741f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c1e1f625`; explore=`a8c7b0de`; inspirations=`a3b654bd`, `12ee5c23`

## Why this mutation
The mutation combines the high-quality price-volume interplay with liquidity-based microstructure anomalies to exit the overcrowded momentum family. By incorporating intraday volume-to-value pressure and smoothing the signal to reduce turnover, we aim to improve risk-adjusted returns and stability, directly addressing the negative Martin ratio and high turnover.

## Insights used
- [strategy_mutation][harmful][high]: The factor is a standard TS_RANK(close, 30), which is a saturated momentum/reversal clone.
- [turnover_regularization][beneficial][medium]: High signal turnover (101.3) significantly penalizes fitness. Increase moving average windows or apply DECAYLINEAR.
- [mechanism_innovation][neutral][high]: Introduce intraday microstructure features like VWAP-to-close deviation.

## Concrete changes from the parent
1. **Implemented a volume-weighted price pressure signal (VWAP deviation).** — This mechanism captures liquidity-driven microstructure anomalies where price deviates from the volume-weighted average, providing a distinct source of alpha from simple momentum.
2. **Applied DECAYLINEAR(..., 20) for smoother cross-sectional ranking.** — Smoothing the signal reduces extreme daily rank flips, significantly lowering turnover penalties and improving the stability of the long-only book.

