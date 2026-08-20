# Factor `5b4a34a7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`66b3c91b`; explore=`6914f749`; inspirations=`6f4c00a1`, `4374ade1`

## Why this mutation
I am combining the high-conviction intraday microstructure insight from Parent 1 with a volatility-adjusted liquidity filter to address the signal-decay and drawdown issues identified in Parent 2. By replacing the brittle RSIQARE_T momentum with a multi-scale decay of VWAP-pressure and volatility-normalized turnover, I expect to improve both the decay horizon and the Martin ratio.

## Insights used
- turnover_optimization
- new_mechanism
- strategy_mutation

## Concrete changes from the parent
1. **Replace simple trend-momentum with volatility-adjusted intraday pressure. Specifically, calculating (Close/VWAP - 1) / (Parkinson Volatility + 1e-9) to filter out high-volatility noise.** — Volatility-adjustment forces the model to prioritize stable price-volume relationships over lottery-like spikes, which directly addresses the poor drawdown profile (Martin ratio) observed in the lineage.
2. **Implement a 63-bar (quarterly) DECAYLINEAR to improve information horizon and reduce turnover penalty.** — Institutional rebalancing often happens on a quarterly cycle; smoothing the signal over 63 bars aligns the decay with the underlying market structure and reduces the regularizer penalty.

