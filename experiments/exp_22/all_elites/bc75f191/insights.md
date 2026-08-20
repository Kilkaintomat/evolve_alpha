# Factor `bc75f191` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`26662550`; explore=`c021bc42`; inspirations=`d6dca84c`, `9f790892`

## Why this mutation
I am combining the microstructure-sensitive low-close ratio with a VWAP-pressure mechanism to capture relative price-to-fair-value positioning, while using an expanded 60-day window and decay smoothing to address the high-turnover/short-horizon issues identified in lineage. This dual-signal approach improves the stability of the ranking and neutralizes the factor to increase its persistence across different volatility regimes.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_exploration][beneficial][high]
- [strategy_mutation][rigid][medium]

## Concrete changes from the parent
1. **Integration of VWAP-based price pressure and relative price-support signal; specifically combined a low-to-close rank for support with a close-to-vwap deviance for microstructure efficiency.** — This targets the identified microstructure inefficiencies rather than simple momentum. By capturing both support levels (low/close) and execution pressure (close/vwap), the factor creates a more robust signal for short-term mean reversion.
2. **Extended windowing and signal smoothing using a 60-day period; specifically replaced shorter 20-day rank windows with 60-day windows and increased the DECAYLINEAR smoothing horizon.** — This addresses the lineage insight that short windows produce transient, high-turnover signals. Extending the horizon captures more persistent alpha and aligns the signal decay with observed market microstructure patterns.

