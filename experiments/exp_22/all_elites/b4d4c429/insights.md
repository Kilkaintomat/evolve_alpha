# Factor `b4d4c429` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d6dca84c`; explore=`26662550`; inspirations=`8fefb0b8`, `653beeb9`

## Why this mutation
Combining the high-performing momentum mechanism of Parent 1 with the liquidity-sensitive microstructure insights from Parent 2. I introduced a Z-scored liquidity adjustment and expanded the window to 20 days to improve robustness while maintaining structural diversity.

## Insights used
- The factor uses 2-day volume changes and 1-day price returns. Given the high style correlation with known anomalies, consider replacing volume-log with turnover-ratio or relative-volume
- The factor relies on simple momentum, which suffers from high style correlation (0.887). Introduce a macro-conditioned tilt
- Add a cross-sectional lead-lag component by interacting the current momentum with the lagged market return (mkt_ret.shift(1))

## Concrete changes from the parent
1. **Implemented a Z-score normalized liquidity adjustment for the momentum signal.** — Normalizing the liquidity impact via cross-sectional Z-score prevents extreme illiquidity spikes from distorting the momentum signal, improving cross-sectional stability.
2. **Integrated a lead-lag interaction with market return and applied a 20-day decay smoothing.** — Interacting with lagged market return captures lead-lag effects while the 20-day DECAYLINEAR smoothing reduces high-frequency turnover, directly addressing the high-turnover penalty.

