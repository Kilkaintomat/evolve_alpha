# Factor `a6fd7e09` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`342929e0`; explore=`fc6242a1`; inspirations=`3db72cb8`, `6610f7a1`

## Why this mutation
I introduced a path-quality mechanism using proximity to rolling bounds to identify over-extended momentum, and replaced the rigid static microstructure scaling with a dynamic volatility-adjusted multiplier. This approach targets under-represented structural alpha (path-quality) while refining the existing momentum/macro strategy to improve risk-adjusted consistency.

## Insights used
- Introduce a path-quality mechanism using TS_MAX and TS_MIN to measure range-normalized proximity to recent highs/lows, capturing behavioral 'over-extension' rather than just residual momentum.
- The microstructure component (vwap_divergence) is a static linear term (-0.2 *). Cross-sectionally scale this by the rolling TS_STD of the divergence to prioritize high-conviction price-pressure anomalies.

## Concrete changes from the parent
1. **Integration of path-quality signal normalizing current price relative to 60-bar extremes.** — Measures behavioral over-extension, providing an alternative alpha source to pure residual momentum and reducing crowding near momentum style anchors.
2. **Dynamic scaling of price-pressure signals using rolling cross-sectional dispersion (TS_STD).** — Replaces static linear coefficients with a volatility-aware multiplier to emphasize high-conviction microstructure anomalies and dampen noise during low-volatility periods.

