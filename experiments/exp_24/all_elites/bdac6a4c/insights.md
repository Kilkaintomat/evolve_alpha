# Factor `bdac6a4c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d004d166`; explore=`3a6eded2`; inspirations=`921a1e7b`, `86cd254a`

## Why this mutation
This mutation preserves the structural alpha components (idiosyncratic return and lead-lag) while addressing the high turnover and liquidity issues identified in the lineage. By introducing a more responsive decay smoothing and an intraday gap-alpha component, we aim to improve both the information decay horizon and the consistency of the risk-adjusted returns.

## Insights used
- High signal_turnover_ann (40.8) penalizes fitness (reg=0.102).
- Add a 'gap' factor (Open/Close ratio) to capture intraday microstructure
- Reduce decay windows to improve response time.

## Concrete changes from the parent
1. **Reduced smoothing decay windows and replaced static decay with a more responsive EMA-blending mechanism.** — Existing windows (500/250) were too aggressive in smoothing, causing the signal to lag and increasing the turnover penalty; shorter windows (120/60) improve IC responsiveness.
2. **Introduced an overnight gap factor based on the Log(Open/Close_prev) ratio.** — This captures intraday information diffusion that daily returns miss, adding a distinct alpha component to the existing residual-momentum and lead-lag signals.
3. **Normalized the regime mask using softer scaling and introduced a volatility-scaling term.** — Standardized the regime mask to be less binary and added inverse-volatility scaling to penalize high-volatility, low-quality regimes, directly helping the martin_recency metric.

