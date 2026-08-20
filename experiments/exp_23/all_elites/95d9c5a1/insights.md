# Factor `95d9c5a1` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`57dfbefd`; explore=`7d7e9a87`; inspirations=`d1e10707`, `a56fcc4b`

## Why this mutation
I have redesigned the signal to move beyond simple directional counts by integrating microstructure-aware flow (VWAP deviation) and volatility-responsive scaling. By incorporating both overnight gap behavior and volume-based weighting, the factor captures persistent microstructure frictions while explicitly regularizing against high-volatility regimes.

## Insights used
- Introduce a liquidity-weighted mechanism using Amihud illiquidity proxy (returns/volume) instead of simple relative volume to capture microstructure frictions that persist across market regimes.
- Combine the directional count with an overnight gap component (open/close ratio) to capture short-term microstructure noise not currently exploited by the 60-day trend.
- Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.

## Concrete changes from the parent
1. **Integrated an overnight gap component and VWAP-deviation signal to measure short-term microstructure noise and price-flow pressure.** — Moving from raw daily binary counts to a continuous flow-based signal (Close/VWAP - 1) allows for more granular ranking and captures persistent microstructure frictions that drive price discovery.
2. **Implemented volatility-normalized scaling for the factor output.** — Scaling by the trailing standard deviation of returns ensures the signal remains robust during volatile market regimes, preventing noisy periods from dominating the weight allocation.

