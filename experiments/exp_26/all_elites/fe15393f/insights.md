# Factor `fe15393f` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a0fe1db4`; explore=`891667bd`; inspirations=`731c2539`, `4c2a085a`

## Why this mutation
The previous attempt at a 252-day decay signal suffered from extreme lag and zero IC. This version reinvents the mechanism by replacing the stale decay with a fast-switching microstructure signal based on overnight gaps and intraday pressure, and adds a volatility-of-volatility filter to address the tail-risk identified in the lineage.

## Insights used
- The 60-bar EMA smoothing is excessive, leading to an extremely high rank autocorrelation (0.998). Reduce smoothing window to improve sensitivity to recent return regimes and increase rank signal turnover.
- The current model lacks an overnight-intraday decomposition. Introduce a gap-based signal (Open/Close) to exploit overnight liquidity patterns, which are distinct from the current volume-based trend logic.
- The factor fails to capture short-term microstructure frictions. Evidence: ic_decay_horizon_raw is 1.5, showing rapid information loss. Mutation: Explore overnight vs intraday return gaps or VWAP pressure signals which are less saturated.

## Concrete changes from the parent
1. **Replaced the slow 252-day decay with a composite microstructure signal using overnight gaps and intraday vwap-price pressure.** — High autocorrelation and low IC indicated the previous signal was too slow and stale; switching to microstructure-based signals (gaps and pressure) improves responsiveness to short-term idiosyncratic information.
2. **Introduced a Parkinson volatility-of-volatility (vol-of-vol) filter.** — Addresses the negative Martin ratio by identifying and damping assets experiencing rapid volatility shocks, which previously acted as 'lottery' blow-up traps.

