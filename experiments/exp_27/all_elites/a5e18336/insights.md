# Factor `a5e18336` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`998bea36`; explore=`3936fa58`; inspirations=`372753ca`, `309389b7`

## Why this mutation
The current factor suffers from extreme autocorrelation (0.997), suggesting a stagnant signal. By incorporating a VWAP-based pressure measure and shortening the decay window, we aim to improve responsiveness while maintaining the liquidity-based alpha mechanism.

## Insights used
- strategy_mutation
- threshold_tuning
- mechanism_exploration

## Concrete changes from the parent
1. **Integrated a VWAP-to-close deviation measure to capture intraday microstructure pressure.** — VWAP residuals provide a higher-frequency signal of institutional demand than daily correlation alone, improving the capture of entry/exit supply-demand imbalances.
2. **Reduced DECAYLINEAR smoothing window from 60 to 40 bars.** — The previous window was too long, leading to excessive autocorrelation. Shortening it increases signal sensitivity to recent market moves, helping to lower the raw autocorrelation closer to target levels.
3. **Increased the liquidity gate window to 120 bars.** — A wider gate ensures that the liquidity regime is persistent rather than transient, filtering for names with more stable volume-backed price formation.

