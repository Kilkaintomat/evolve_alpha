# Factor `c6c543d5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e334764e`; explore=`8c375afa`; inspirations=`598c0f6a`, `faaa4c63`

## Why this mutation
The refined strategy replaces a rigid trend-following SLOPE_T with a responsiveness-focused microstructure signal by combining intraday VWAP pressure and overnight gaps. By incorporating volatility-normalization and ZSCORE-based cross-sectional scaling, the model improves signal sensitivity while maintaining stability for beta-neutral book projection.

## Insights used
- strategy_mutation[rigid][medium]
- mechanism_shift[beneficial][high]
- strategy_mutation[fragile][medium]

## Concrete changes from the parent
1. **Replaced simple price slope with VWAP pressure and overnight gap decomposition.** — Moving from a linear price trend to a microstructure-based VWAP pressure and overnight gap indicator captures structural market inefficiencies. This diversifies the information source and reduces crowding with momentum styles.
2. **Implemented volatility-normalized scaling for signal robustness.** — Integrating TS_STD normalization into the signal calculation dampens the impact of regime-based volatility spikes, preventing the factor from overreacting to noisy periods and improving the Sharpe ratio.
3. **Applied ZSCORE rank normalization for beta-neutral compatibility.** — ZSCORE-based cross-sectional normalization ensures that the signal is centered and scaled appropriately before projection, reducing undesired exposure and improving the beta-neutral book's net_pnl.

