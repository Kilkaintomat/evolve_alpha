# Factor `998b2822` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`691f2b36`; explore=`db30e52a`; inspirations=`e1fdc0ed`, `0b4d1f2d`

## Why this mutation
The current factor suffers from high turnover and inconsistent performance across regimes. I am introducing a Corwin-Schultz spread proxy to replace the Parkinson-only liquidity filter and applying a final stage volatility normalization to address drawdown inconsistency and improve the RankICIR, leveraging beneficial insights about microstructure friction and policy normalization.

## Insights used
- [strategy_mutation][fragile][medium]: The composite signal combines momentum, gap, and liquidity in a multiplicative way. Introduce a cross-sectional ZSCORE to each component before multiplication to prevent outliers in one variable from dominating the rank.
- [mechanism_expansion][beneficial][high]: Explore 'microstructure friction' by adding a Corwin-Schultz spread proxy (high/low ratios over 2 days) to replace or complement the current Parkinson/turnover-based liquidity risk component.
- [strategy_mutation][beneficial][high]: Negative martin_recency (-2.947) suggests significant drawdown inconsistency. Apply a volatility-normalization step (TS_STD) at the final stage instead of just the start to smooth out performance across regimes.

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread proxy to improve liquidity measurement.** — Corwin-Schultz provides a better estimate of hidden transaction costs than simple Parkinson range, capturing microstructure friction that better filters out illiquid, high-slippage names.
2. **Z-SCORE normalized components before multiplicative compounding.** — Multiplicative factors are prone to rank-outliers when one variable spikes; z-scoring each component ensures stable contribution to the final signal rank.
3. **Added terminal cross-sectional volatility normalization.** — Normalizing the final signal by its cross-sectional volatility reduces regime-specific noise and improves consistency across time blocks, directly targeting the negative martin_recency.

