# Factor `dc5f69c2` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cc7bf032`; explore=`fe15c2c0`; inspirations=`a71762e7`, `63e56bc4`

## Why this mutation
This factor combines a microstructure liquidity measure (Amihud) with a price momentum trend while applying volatility normalization and signal smoothing. By shifting away from raw binary up-day counts toward continuous risk-adjusted signals, we improve the signal-to-noise ratio and reduce reliance on high-turnover noise.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [signal_tuning][beneficial][high]

## Concrete changes from the parent
1. **Introduced a volatility-adjusted liquidity anomaly using the Amihud proxy (daily return relative to ruble turnover).** — Microstructure frictions are persistent. Dividing returns by turnover helps identify stocks where price moves are unsupported by liquidity, which is a structural signal of potential reversal.
2. **Implemented signal smoothing via EMA and cross-sectional Z-scoring.** — Smoothing reduces daily churn, while Z-scoring ensures that the cross-sectional ranking is robust to price-level outliers and stable across the cross-section.

