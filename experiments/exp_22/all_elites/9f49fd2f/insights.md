# Factor `9f49fd2f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`420f72f4`; explore=`63e56bc4`; inspirations=`cc7bf032`, `561ee411`

## Why this mutation
This model addresses the high-turnover/low-persistence issue identified in recent generations by combining the structural signal of price-VWAP divergence with a decay-linear smoother and a market-residualization step. By filtering the signal with a 20-day trend indicator, we aim to penalize counter-trend entries that previously eroded PnL, creating a more robust mean-reversion mechanism.

## Insights used
- The current factor (low/close) is too volatile and churns excessively (turnover_ann=269.6). Use a time-series smoother like EMA or DECAYLINEAR to reduce signal noise and turnover.
- Factor lacks time-series context. Introduce path-dependency by comparing the current 'low/close' ratio to its own 60-bar historical maximum or mean to capture mean-reversion anomalies.
- Improve risk-adjusted performance by introducing a 'trend-filtered' component. Multiply the VWAP divergence by the sign of the 252-day trend to avoid counter-trending against long-term momentum.

## Concrete changes from the parent
1. **Introduced a DECAYLINEAR smoother for the divergence factor.** — High-frequency microstructure signals are often noise-heavy; applying a decay-linear filter reduces turnover and improves persistence of the signal, which is critical for surviving the transaction cost penalty.
2. **Added a trend-filter using the sign of a 252-day return gradient.** — Reversal signals are most effective when they align with or respect the prevailing regime. Filtering counter-trend trades improves the quality of the long-only book and improves RankIC by focusing on high-conviction intraday mean-reversion.

