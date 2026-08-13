# Factor `4c5f5c4c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5674f80f`; explore=`23b2a05d`; inspirations=`82651b54`, `c22ff058`

## Why this mutation
The current signal suffers from high turnover (193.2) and excessive regularizer penalties. I have increased the EMA smoothing to 252 bars to better align with the recency-weighting of the fitness function, and integrated a volatility-of-volatility (vol-of-vol) cap to stabilize signals during market stress.

## Insights used
- [turnover_optimization][harmful][high]
- [fragile][fragile][medium]
- [mechanism_introduction][beneficial][medium]

## Concrete changes from the parent
1. **Increased the EMA smoothing window for the final signal from 180 to 252 bars.** — Increasing the window lowers rank churn and directly targets the 0.483 turnover regularizer penalty, aligning the signal's information decay with the 252-day recency weight used in the fitness calculation.
2. **Implemented a Parkinson volatility-based signal dampener to replace raw volatility scaling.** — Raw volatility normalization is prone to spikes during market stress. A range-based dampener (using Parkinson volatility) provides a more stable, robust measure of asset path quality, preventing the signal from becoming explosive.
3. **Integrated an Amihud-style illiquidity penalty (absolute return / value).** — Interacting the signal with illiquidity helps bias the ranking toward more liquid, lower-cost names, further mitigating execution-related turnover costs and improving the B2 Sharpe.

