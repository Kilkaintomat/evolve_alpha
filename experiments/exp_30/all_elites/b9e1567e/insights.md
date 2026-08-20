# Factor `b9e1567e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`083fe757`; explore=`d740ca76`; inspirations=`66b503d3`, `3957a3e1`

## Why this mutation
I integrated a liquidity-conditioned, overnight-aware alpha signal by combining idiosyncratic momentum with gap-reversal and Amihud liquidity scaling. This approach addresses the high turnover of the original mechanism while introducing price-volume interplay to improve style diversity and fitness.

## Insights used
- The factor has excessive turnover (202.2) and high autocorrelation (0.991), suggesting it is too slow.
- Introduce an overnight gap component (open/close delta).
- Integrate a liquidity-conditioned, overnight-aware alpha signal.

## Concrete changes from the parent
1. **Implemented a multi-component alpha signal combining idiosyncratic trend-following with overnight gap reversal and liquidity scaling.** — Combining idiosyncratic momentum with gap-reversal captures both persistent trends and structural intraday liquidity shifts. Scaling by Amihud liquidity ensures the signal prioritizes tradable assets, reducing execution costs.
2. **Replaced the 40-bar DECAYLINEAR smoothing with a shorter 20-bar window and liquidity-based weighting.** — The original 40-bar smoothing was too slow for MOEX intraday dynamics. A faster window improves information capture, while liquidity scaling ensures the signal reflects robust price discovery.

