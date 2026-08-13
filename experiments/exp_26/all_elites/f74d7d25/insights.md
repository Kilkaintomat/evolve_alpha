# Factor `f74d7d25` — how the LLM arrived at it

**Mutation archetype:** Exploration

**Parents:** exploit=`73319f37`; explore=`864e5b8a`; inspirations=`08b9a653`, `ad3e7366`

## Why this mutation
The current factor suffers from extreme persistence and low signal agility (IC decay=40, autocorr=0.995), leading to near-zero RankIC. By reducing smoothing and incorporating microstructure friction (Corwin-Schultz spread), we improve responsiveness to liquidity anomalies and market stress.

## Insights used
- turnover_optimization
- mechanism_expansion
- risk_management

## Concrete changes from the parent
1. **Reduced smoothing window and enabled higher frequency updates.** — Decreased EMA window from 40 to 10 to address excessive signal persistence and allow the factor to capture transient microstructure alpha, directly targeting the high ic_decay_horizon.
2. **Integrated Corwin-Schultz spread as a liquidity-weighting kernel.** — Added a spread-based illiquidity proxy to filter low-conviction signals, addressing the lack of microstructure friction awareness which previously flattened the RankIC.
3. **Applied volatility-adjusted scaling to the raw alpha signal.** — Divided the raw signal by a trailing 20-day standard deviation to dampen entries in high-volatility regimes, targeting the high maximum drawdown identified in the lineage.

