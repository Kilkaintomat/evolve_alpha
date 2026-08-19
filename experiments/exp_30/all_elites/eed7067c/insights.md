# Factor `eed7067c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`f409f5c4`; inspirations=`c0574e5b`, `cee72b8c`

## Why this mutation
This implementation combines the price-volume interplay (VWAP-to-Close) to capture intraday liquidity anomalies with a market-neutralization mechanism by removing beta-exposure. It addresses the high-turnover weakness of the exploration parent by applying EMA smoothing and ZSCORE normalization to stabilize cross-sectional ordering.

## Insights used
- strategy_mutation
- mechanism_shift
- threshold_tuning

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned alpha using VWAP-to-Close ratio, normalized with ZSCORE to improve cross-sectional dispersion.** — VWAP-to-Close captures microstructure execution pressure which is less crowded than simple moving averages. ZSCORE normalization ensures the factor remains rank-robust regardless of absolute price levels.
2. **Introduced market-neutralization by subtracting beta-weighted market returns.** — Direct subtraction of market-residualized components directly addresses the negative B2_net_pnl observed in lineage, forcing the factor to isolate stock-specific alpha.
3. **Added EMA smoothing to the signal generation process.** — Smoothing via EMA reduces noise-induced turnover, which was a primary bottleneck in previous iterations, helping to lower the turnover penalty.

