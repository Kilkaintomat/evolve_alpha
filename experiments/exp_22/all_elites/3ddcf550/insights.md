# Factor `3ddcf550` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5f1fd159`; explore=`e69fe96e`; inspirations=`b452be60`, `40f9c22a`

## Why this mutation
This mutation preserves the successful portfolio construction of the previous generation while addressing the high turnover and liquidity volatility. By incorporating Amihud liquidity-divergence and a longer-term volatility dampener, the signal becomes more robust and less sensitive to transactional noise.

## Insights used
- turnover_reduction
- risk_management
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated Amihud liquidity-divergence into the alpha signal by measuring the deviation of returns-per-volume from their 60-day mean.** — This mechanism captures institutional microstructure friction more robustly than simple volume-scaling, enhancing the alpha's predictive skill in illiquid names.
2. **Replaced the short-term Parkinson EMA(40) volatility dampener with a 120-day EMA and added a 5-day decay smoothing to the final ranking.** — This significantly reduces noise in the signal and lowers transaction costs by increasing the signal's persistence, directly addressing the turnover regularizer penalty.

