# Factor `3948bec5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dcc1fcb8`; explore=`1020b9a0`; inspirations=`63e90003`, `dcd533e4`

## Why this mutation
This model addresses the high turnover and signal noise by re-introducing the Parkinson volatility dampener to filter out noisy regimes and incorporating an Amihud-liquidity factor to better manage microstructure frictions. By blending momentum with a mean-reverting microstructure component, we aim to diversify the factor away from the style-crowded momentum signals seen in recent generations.

## Insights used
- High turnover (100.4) significantly penalizes fitness.
- Amihud interaction in micro_reversion is underutilized.
- The volatility dampener 1/(1+RANK(vol)^2) is too aggressive.

## Concrete changes from the parent
1. **Re-introduced a volatility dampener using a softer rank-based transformation; specifically used a square root of the rank instead of a squared rank to prevent total signal exclusion in high-volatility regimes.** — High volatility dampeners were previously too aggressive, causing signal gaps. A softer transformation maintains coverage while still penalizing regimes where the momentum signal is most likely to be noise-driven.
2. **Added an Amihud-liquidity risk filter; specifically used ret.abs() / (value + 1e-9) to scale the microstructure component.** — Integrating liquidity risk directly with the mean-reversion signal helps manage microstructure frictions and improves the robustness of the factor against execution noise, which was a highlighted weakness in the previous generation.

