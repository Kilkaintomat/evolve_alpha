# Factor `53254814` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`81ec65e2`; explore=`8686e5da`; inspirations=`5435b286`, `e883a301`

## Why this mutation
This factor departs from simple momentum by combining Parkinson range-normalized intraday pressure with a liquidity-beta interaction. It uses a shorter 15-bar decay window to enhance responsiveness and mitigate the high turnover penalties observed in previous lineage, while prioritizing idiosyncratic skill via beta-residualization.

## Insights used
- [strategy_mutation]
- [turnover_optimization]
- [microstructure_mechanism]

## Concrete changes from the parent
1. **Implemented a Parkinson range-normalized intraday pricing pressure signal to capture microstructure anomalies.** — Parkinson range provides a more stable volatility estimate than standard deviation for intraday intervals, reducing the impact of outliers in high-volatility regimes.
2. **Integrated an idiosyncratic liquidity-beta interaction term to isolate volume-driven microstructure alpha.** — By correlating individual volume shocks with market-wide liquidity fluctuations, the factor targets specific anomalous flows rather than relying on raw volume magnitude.
3. **Reduced the smoothing decay window to 15 bars and implemented rank-normalization within sector clusters.** — A shorter window aligns with the need for lower information decay, while sector-local ranking preserves relative strength signals that global Z-scoring often obscures.

