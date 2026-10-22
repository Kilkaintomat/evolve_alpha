# Factor `4b4f2482` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f3eb8cd3`; explore=`ba2ddd11`

## Why this mutation
The current factors rely on saturated price-momentum or volatility metrics. This mutation introduces a microstructure-based alpha factor using the ratio of volume to turnover to identify liquidity-stressed regimes, combined with price-VWAP deviation as a proxy for transient execution pressure, which is entirely distinct from the legacy momentum/reversal families.

## Insights used
- Leverage microstructure information by using VWAP pressure (close/vwap) or turnover-conditioned returns to move away from the saturated low-volatility factor family.
- The factor utilizes raw returns, ignoring microstructure. Replace with liquidity-conditioned reversal using Amihud (abs(ret)/value) or volume-weighted price deviations (close/vwap) to capture microstructure frictions rather than pure price momentum.

## Concrete changes from the parent
1. **Implemented a microstructure-based factor using the normalized deviation of price from VWAP, scaled by a liquidity filter derived from turnover ratios.** — By focusing on the deviation of the closing price from the volume-weighted average price (VWAP), we capture short-term microstructure execution pressure. Normalizing this by recent turnover ensures we prioritize stocks where this pressure is most informative, shifting the mechanism away from saturated return-based styles.

