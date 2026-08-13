# Factor `96a51289` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1ff34a7a`; explore=`b56eb511`; inspirations=`775f0ce7`, `fd358808`

## Why this mutation
The current signal suffers from extreme high-frequency turnover (52.9) and low persistence (1.2 bar decay), causing heavy turnover penalties. By replacing the brittle raw Amihud/Gap interaction with a rank-normalized, multi-horizon smoothed mechanism, we stabilize signal output and increase the information horizon to align with the beta-neutral book's requirements.

## Insights used
- The signal has extremely low IC decay (1.2 bars) and high turnover (52.9). Increase the DECAYLINEAR window from 25 to 60+ to force smoother, more persistent positioning and reduce turnover costs.
- The combination (gap * flow) / amihud is sensitive to outliers. Use ZSCORE or log-transform the amihud component to prevent extreme values from dominating the cross-sectional rank.
- Amihud liquidity uses a 20-bar lookback. Given its high impact on signal volatility, expand this to 40 or 60 bars to better match the 250-bar liquid universe requirement and stabilize the denominator.

## Concrete changes from the parent
1. **Extended smoothing horizons and applied rank-normalization to signal components; specifically increased DECAYLINEAR from 25 to 60 bars and Amihud lookback from 20 to 60 bars.** — Increasing the smoothing window directly addresses the excessive turnover identified in the lineage, while expanding the liquidity lookback ensures the denominator is more stable, preventing explosive signal values during periods of low liquidity.
2. **Implemented robust rank-based normalization for all signal components before interaction; replaced direct ratio operations with rank-normalized ratios.** — By operating on ranks instead of raw values, we eliminate outlier sensitivities that previously caused the signal to dominate cross-sectional rankings inconsistently, improving beta-neutral book stability.

