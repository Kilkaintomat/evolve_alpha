# Factor `b15fd766` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`892fab0c`; explore=`bbad8201`; inspirations=`31e8b761`, `ff05fe68`

## Why this mutation
I synthesized an Amihud-based liquidity risk mechanism with a recency-weighted price signal to address the high style-correlation and consistency issues of the IMAX30 parent. By conditioning the price-high anomaly on abnormal volume and Amihud illiquidity, I force the signal to prioritise high-conviction moves while reducing turnover through a decay-weighted smoothing approach.

## Insights used
- [mechanism_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integration of liquidity-weighted microstructure signal; specifically combining the IMAX30 recency signal with Amihud-style illiquidity (abs(ret)/value) and abnormal volume (vol/EMA(vol)).** — Simple momentum or recency factors are saturated and style-correlated. By conditioning on volume-weighted liquidity, we capture microstructure frictions that are less style-correlated with simple price momentum, improving the alpha mechanism's uniqueness.
2. **Added dynamic turnover control via decay-weighted smoothing; specifically replacing direct rank normalization with a volatility-adjusted rank of an EMA-smoothed signal.** — The high turnover (signal_turnover_ann 55.7) was a key constraint. EMA smoothing and rank-based normalization ensure persistence and prevent the factor from flipping positions too rapidly, increasing the signal's information horizon.

