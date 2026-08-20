# Factor `fad57259` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e8386fe8`; explore=`faaa4c63`; inspirations=`598c0f6a`, `e334764e`

## Why this mutation
This mutation stabilizes signal churn by replacing the brittle 20-bar DECAYLINEAR with a robust 60-bar EMA, and incorporates a Corwin-Schultz microstructure proxy to capture reversal alpha missing from the price/vwap gap approach. These changes aim to improve the Martin ratio by reducing noise-driven turnover and enhancing the cross-sectional signal quality.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Increased the smoothing window using EMA and switched from a linear decay to exponential decay for more persistent signal behavior.** — Signal turnover was excessively high (65.5). By extending the smoothing window to 60 bars and using EMA, we stabilize the ranking, reduce turnover costs, and align better with the T+1 execution lag.
2. **Integrated a Corwin-Schultz spread proxy (high/low price ratio) to measure intraday volatility and microstructure friction.** — Integrating the H/L ratio provides a direct measure of microstructure friction, which serves as a powerful source of reversal alpha that is orthogonal to the existing momentum-style price/vwap gap signals.
3. **Replaced rank-based volume normalization with a volatility-weighted liquidity measure.** — Rank-based volume often over-weights illiquid assets during minor spikes. Volatility-weighting (using Parkinson volatility) provides a more robust, stable liquidity measure that scales the signal consistently across regimes.

