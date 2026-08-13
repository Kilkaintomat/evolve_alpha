# Factor `10021f66` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5d462e6c`; explore=`4374ade1`; inspirations=`6f4c00a1`, `61076f89`

## Why this mutation
The signal structure is refined to address high turnover by introducing a 5-day EMA smoothing and replacing raw Z-scores with rank-based normalization to improve stability. We incorporate an overnight gap component to leverage microstructure frictions, effectively replacing the noisy 7-day mean reversion component.

## Insights used
- turnover_regularization
- strategy_mutation
- volatility_scaling

## Concrete changes from the parent
1. **Implemented a dual-component microstructure signal combining VWAP-to-close deviation with an overnight-intraday decomposition.** — Separating overnight gap behavior from intraday price pressure isolates distinct micro-structural anomalies, reducing noise compared to a single-window mean reversion.
2. **Replaced ZSCORE normalization with RANK and added a 5-day EMA for signal smoothing.** — RANK provides robust cross-sectional stability against outliers, while the 5-day EMA significantly reduces signal volatility, curbing the turnover penalty identified in lineage.

