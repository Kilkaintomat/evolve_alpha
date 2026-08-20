# Factor `1ef8871d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d45eacbb`; explore=`fa537546`; inspirations=`c7fe24f1`, `a666c137`

## Why this mutation
I am introducing a dynamic microstructure filter (Amihud-based) to replace volatile volume-only shocks, and switching from a multiplicative signal synthesis to an additive one to reduce noise sensitivity. These changes directly address the excessive turnover penalty and high MDD observed in Parent 2 while preserving the macro-regime tilt that provides idiosyncratic alpha.

## Insights used
- strategy_mutation: High style_max_corr (0.853) indicates this is a momentum-liquidity hybrid clone. Replace volume-weighted macro regression with a path-quality metric like rolling Sharpe or drawdown to differentiate from momentum archives.
- strategy_mutation: beneficial: The Amihud-based liquidity filter (RANK) is too static. Replace with a dynamic microstructure proxy like Corwin-Schultz spread (high/low ratios) to capture time-varying liquidity risk better.
- strategy_mutation: beneficial: MDD of 0.52 is problematic. Incorporate a rolling volatility-adjustment (e.g., ZSCORE of raw_alpha by TS_STD) to prevent excessive exposure during high-volatility market regimes.

## Concrete changes from the parent
1. **Replaced the multiplicative combination of VWAP divergence and volume with an additive composite using Z-scored components.** — Multiplicative rank signals are prone to creating sharp discontinuities; additive logic with ZSCORE normalization provides a smoother, more continuous alpha surface that is less susceptible to noise.
2. **Introduced a volatility-adjusted liquidity filter using the Amihud ratio, combined with a rolling volatility adjustment (TS_STD).** — Standardizing the alpha signal against its own volatility helps normalize exposure across different regimes, directly addressing the high MDD and poor tail consistency observed in previous lineage.

