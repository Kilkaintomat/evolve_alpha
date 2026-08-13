# Factor `9b948d44` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1f5e5aa4`; explore=`3a1847f5`; inspirations=`372753ca`, `afa901a8`

## Why this mutation
The mutation replaces the high-turnover, noisy intraday wick signal with a persistent, liquidity-microstructure-aware mechanism inspired by Amihud-style impact. By utilizing rolling volatility normalization and EMA smoothing, we directly address the high turnover penalty and low signal consistency observed in parent programs.

## Insights used
- The factor has an extremely high turnover (signal_turnover_ann: 293.7) and low information decay (ic_decay_horizon_raw: 1.0), causing high costs. Introduce moving averages or decay functions to slow the signal.
- Current factor (open-volume correlation) shows poor fitness (-3.5) and high turnover (111.8). The mechanism is noise-sensitive; replace with path-quality or liquidity-based anomalies as these are currently underexplored.
- Turnover is excessive (111.8), resulting in a high penalty (0.279). Incorporate DECAYLINEAR or EMA smoothing on the output factor to enforce persistence and reduce the turnover regularizer.

## Concrete changes from the parent
1. **Implemented a liquidity-impact factor using daily return absolute magnitude scaled by dollar volume, normalized by rolling volatility.** — This replaces noise-sensitive intraday metrics with a persistent measure of price impact relative to liquidity. It targets the underexplored microstructure niche and provides a more stable alpha signal.
2. **Applied an EMA-based decay filter to the output signal to improve persistence.** — High turnover is a primary fitness killer in the current strategy; forcing signal smoothness via EMA reduces the turnover penalty and improves the information decay profile.

