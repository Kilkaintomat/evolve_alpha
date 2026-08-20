# Factor `09f0b90d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`cd11ea1a`; explore=`c00a8ebb`; inspirations=`7b2d696b`, `1cccc7cf`

## Why this mutation
The current factor suffers from high turnover and style crowding (high style_max_corr). I am replacing the rigid residual momentum component with a cross-sectional lead-lag mechanism and introducing a rank-based Amihud liquidity-beta core to reduce style overlap and improve signal persistence.

## Insights used
- strategy_mutation: High turnover (174.5) penalizes fitness.
- new_mechanism: Introduce an overnight-intraday decomposition (open/close gaps).
- strategy_mutation: Shift the mechanism towards liquidity-beta (Amihud) or cross-sectional lead-lag.

## Concrete changes from the parent
1. **Replaced residual momentum with a lead-lag mechanism combined with a Z-scored Amihud liquidity proxy.** — Residual momentum is saturated in the archive and prone to crowding; switching to lead-lag and microstructure-based liquidity signals like Amihud provides a more structural, persistent source of alpha.
2. **Introduced an overnight-intraday gap decomposition to capture distinct persistence regimes.** — Overnight and intraday shocks convey different information; separating them allows the model to react differently to overnight gaps versus continuous trading flow, enhancing predictive power.
3. **Replaced the global Parkinson volatility multiplier with a cross-sectional RANK-based volatility penalty.** — Global multipliers often result in extreme outliers that drown out smaller signals in the cross-section; RANK-based normalization ensures that the volatility threshold is relative to the current universe, improving cross-sectional stability.

