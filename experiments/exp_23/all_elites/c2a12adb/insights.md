# Factor `c2a12adb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`065880c8`; explore=`1b7b9636`; inspirations=`197ef987`, `c5b8456c`

## Why this mutation
This evolution improves turnover efficiency by replacing the brittle liquidity gate with a softer sigmoid function while refining the volatility regime-damping mechanism. By shifting from a simple clipped ZSCORE to a smoother activation and lengthening the final EMA smoothing, we expect to reduce transaction costs and improve overall Sharpe ratio.

## Insights used
- strategy_mutation
- liquidity_gate
- regime_damping

## Concrete changes from the parent
1. **Softened the binary liquidity gate threshold by reducing the sigmoid coefficient from 8.0 to 4.0.** — High-intensity gates create jerky, binary entry/exit signals that inflate turnover; softening this transition allows for more gradual, cost-effective liquidity filtering.
2. **Replaced the clipped ZSCORE regime gate with a smooth sigmoid damping function for volatility.** — Clipping effectively discards signal information for low-volatility assets; soft damping preserves the rank order of low-volatility stocks while still suppressing high-volatility regimes.
3. **Increased the final signal EMA smoothing window from 12 to 20 bars.** — The original 12-bar window was overly responsive, leading to high signal turnover and poor autocorrelation; a 20-bar window provides better persistence without sacrificing predictive horizon.

