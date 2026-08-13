# Factor `c414b52e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bc100e6b`; explore=`c3084ea9`; inspirations=`cad0125d`, `1a7a4e80`

## Why this mutation
Acting on the harmful effect of exponential liquidity mapping and the potential for multi-horizon signal blending, I replaced the brittle exponential Amihud with a rank-based robust liquidity proxy and introduced a dual-horizon trend mechanism. This combination aims to preserve the structural stability of the parents while enhancing responsiveness to short-term reversal and reducing the sensitivity that previously damaged the Martin ratio.

## Insights used
- The current signal blends 4 components (trend, gap, liquidity, vwap) with fixed 0.2-0.3 weights. Fitness core is 1.38 but Martin ratio is poor (-5.44); mutation should dynamically weight components based on their recent local RankIC.
- Liquidity filter uses exponential of negative Amihud. The negative sign is correct for liquidity, but the exponential mapping is extremely sensitive to outliers, potentially causing the low Martin ratio (-5.44). Try a rank-based robust mapping.

## Concrete changes from the parent
1. **Replaced exponential Amihud liquidity scaling with a rank-based robust liquidity proxy.** — Exponential mappings of liquidity metrics are prone to outlier sensitivity, causing erratic signal shifts and poor risk-adjusted performance. Using RANK provides a more stable, bounded input for the signal synthesis.
2. **Introduced a dual-horizon mechanism by blending 20-bar reversal and 120-bar trend persistence.** — Integrating different time horizons diversifies the alpha source and improves responsiveness to short-term microstructure frictions while retaining long-term trend predictive power, directly addressing the low information decay horizon.

