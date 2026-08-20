# Factor `2b30c21e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9160d41e`; explore=`0a53e439`; inspirations=`62137944`, `958ea781`

## Why this mutation
The current net directional count mechanism is overly simplistic and high-turnover. By shifting towards a volume-price divergence mechanism utilizing liquidity-weighted indicators and applying a long-memory DECAYLINEAR smoother, we target more persistent structural alpha while aggressively penalizing the turnover that previously destroyed fitness.

## Insights used
- The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- Replace binary price-direction count with intraday liquidity anomalies using 'turnover' or 'vwap' deviations, which are less explored than price-momentum variants.
- Include 'value' or 'volume' in the signal calculation (e.g., volume-weighted price change) to account for liquidity-based microstructure frictions instead of pure price counts.

## Concrete changes from the parent
1. **Replaced simple price direction count with a volume-weighted liquidity pressure signal.** — Simple momentum is crowded; using VWAP vs Price divergence provides a more structural, microstructure-sensitive signal that is less prone to pure momentum style-clone rejection.
2. **Increased signal smoothing window from 40 bars to 180 bars using DECAYLINEAR.** — High signal turnover (992.4) was the primary fitness killer. Increasing the lookback and using linear decay forces the ranking to be more persistent, reducing trading costs.

