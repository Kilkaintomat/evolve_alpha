# Factor `98ea55f3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41c23d0e`; explore=`2046a81c`; inspirations=`630512e3`, `56d17753`

## Why this mutation
The current factor suffers from high signal turnover (70.4) and inconsistent performance. I am integrating a cross-sectional liquidity filter (Amihud) to replace the noisy Corwin-Schultz scaling and extending the EMA smoothing window to 252 days to align with the slow-factor objective, while adding an explicit overnight/intraday return interaction to diversify beyond simple momentum.

## Insights used
- [strategy_mutation][beneficial][medium]
- [matrix_reinitialization][beneficial][high]
- [policy_bias_optimization][fragile][high]

## Concrete changes from the parent
1. **Replaced the Corwin-Schultz spread estimator with a direct Amihud illiquidity impact measure.** — The previous liquidity scaling was redundant and noisy; Amihud illiquidity provides a more direct relationship between market impact and price movement, reducing the factor's sensitivity to microstructure noise.
2. **Increased EMA signal smoothing span from 120 to 252 days.** — Extending the decay constant to one full year significantly lowers annual signal turnover, which is essential for improving net_pnl in a fee-charged environment.
3. **Introduced an overnight vs intraday return decomposition component.** — Decoupling returns into overnight gaps and intraday momentum adds a non-correlated anomaly source, reducing reliance on simple price-only momentum which tends to cluster in style-space.

