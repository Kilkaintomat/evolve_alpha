# Factor `4f3dcef7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a23ea9e0`; explore=`1e725c2a`; inspirations=`1b347e06`, `0527afec`

## Why this mutation
This mutation preserves the microstructure VWAP-close pressure mechanism while replacing the volatile Brent trend filter with a more robust, stock-specific Amihud liquidity intensity measure. By increasing the EMA smoothing window and incorporating a cross-sectional liquidity penalty, we stabilize the ranking to address the excessively high signal turnover and poor beta-neutral performance noted in the lineage.

## Insights used
- The current signal uses volatility intensity (Parkinson/Realized) and trend persistence. The negative RankIC (-0.0153) and RankICIR (-0.096) suggest the logic is inverted or misaligned with current regime dynamics.
- Factor autocorrelation is 0.994, indicating extreme sluggishness. The 20-day EMA and 20-day window are too slow, preventing the signal from adapting to liquidity shifts. Reduce windows to 5-10 days.
- Replace the volatility intensity ratio with a liquidity-adjusted Amihud metric (abs(ret)/value) or Corwin-Schultz spread proxy to better target microstructure anomalies that are currently underexplored.

## Concrete changes from the parent
1. **Replaced the Brent-trend macro filter with an Amihud liquidity intensity measure; specifically calculated as trailing 20-day mean of absolute return divided by daily turnover volume.** — The previous Brent trend was too noisy and globally applied; swapping to a stock-specific liquidity measure allows the ranking to better differentiate between idiosyncratic microstructure frictions and systemic noise.
2. **Increased the EMA smoothing window from 20 bars to 40 bars and applied a stronger cross-sectional turnover regularizer.** — High historical turnover regularizer drag (0.178) necessitated a smoother signal to preserve capital and improve the Martin ratio, ensuring the strategy focuses on persistent anomalies rather than ephemeral noise.

