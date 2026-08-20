# Factor `1b623084` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`752dd0fe`; explore=`fe370152`; inspirations=`f6b662a2`, `e40fdb86`

## Why this mutation
This model evolves the volume-weighted directional pressure mechanism by introducing macro-regime conditioning (USDRUB) and reducing turnover through EMA-based smoothing. By replacing rigid binary volume signs with Z-scored relative returns and incorporating volatility-scaling, the signal becomes more robust to regime shifts and liquidity-driven noise.

## Insights used
- The current factor uses volume-weighted price direction over a 30-day window. With style_max_corr of 0.718, it is too similar to existing momentum factors. Introduce liquidity-weighted price pressure like VWAP-close divergence.
- The martin_recency of -3.598 suggests inconsistent performance across time blocks. Incorporate a volatility-adjustment (e.g., divide by TS_STD of returns) to dampen signals during high-volatility, low-quality regimes.
- Integrate USDRUB or brent returns as a scaling factor for the volume-direction signal to capture macro-regime dependency in price trends.

## Concrete changes from the parent
1. **Implemented macro-regime conditioning by scaling the core alpha factor with the trend of USDRUB.** — Integrating macro indicators allows the factor to adjust its directional bias based on currency risk regimes, improving performance consistency across different market cycles.
2. **Replaced binary volume-sign logic with volume-weighted Z-scored relative return momentum.** — Continuous relative returns capture finer cross-sectional differences than binary thresholds, reducing signal noise and improving the factor's information density.
3. **Added volatility-scaling using a trailing standard deviation divider.** — Dampening signals in high-volatility regimes protects the factor from spurious breakouts and improves the recency-weighted Martin ratio.

