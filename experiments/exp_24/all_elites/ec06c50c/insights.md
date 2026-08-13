# Factor `ec06c50c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a440d1a6`; explore=`f19b08d3`; inspirations=`c3c763fd`, `a5539680`

## Why this mutation
I am combining the microstructure pressure signals from the parent with a new cross-sectional liquidity-rank normalization to dampen extreme turnover while maintaining responsiveness. By moving beta-neutralization to the returns and using rank-based liquidity scaling, I am addressing the high turnover and IC issues identified in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: Factor autocorrelation (0.995) is extremely high, indicating excessive signal stability and low turnover. This limits responsiveness to regime shifts. Target lower autocorrelation by reducing DECAYLINEAR windows or introducing more volatile components.
- [strategy_mutation][beneficial][medium]: Introduce a liquidity-conditioned mechanism using the 'value' input (turnover ratio). Current impact_bias uses raw value, which may be biased by market-wide volume spikes. Use a rank-based normalization to isolate stock-specific liquidity shocks.
- [strategy_mutation][beneficial][high]: The current signal includes a raw alpha_ret (residual) component. Add a 'memory' factor using TS_RANK or TS_MEAN of the residuals over 5 days to capture momentum in the beta-residual space specifically.

## Concrete changes from the parent
1. **Implemented rank-based liquidity normalization using turnover ratio instead of raw value-to-volume.** — Normalizing by the cross-sectional rank of volume metrics relative to history isolates stock-specific liquidity shocks from market-wide volume trends, reducing noise in the signal.
2. **Integrated a 5-day memory component (TS_MEAN of residuals) into the alpha construction.** — Capturing recent momentum in idiosyncratic returns helps refine the ranking beyond pure residual returns, which improves the capture of persistent short-term alpha.
3. **Reduced smoothing window and standardized signal via ZSCORE before ranking.** — Faster decay combined with cross-sectional ZSCORE distribution normalization helps combat the high autocorrelation and churn identified in the lineage.

