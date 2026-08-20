# Factor `f4adcfc8` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`e7ca59a4`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `90d0f314`

## Why this mutation
The signal currently suffers from high turnover and weak recency-adjusted performance. I am refining the microstructure components by replacing the static EMA spread proxy with a turnover-relative measure and introducing a dynamic Amihud liquidity threshold to improve alpha stability during market-wide liquidity regimes.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced static EMA spread proxy with a volume-relative microstructure measure.** — Transaction costs and microstructure frictions scale with liquidity; normalizing the bid-ask spread proxy by daily turnover provides a more accurate representation of true trading costs for institutional books.
2. **Introduced dynamic Amihud liquidity thresholding.** — Static sigmoids fail during regimes of market-wide liquidity contraction. Using a 252-day trailing percentile ensures the liquidity filter adapts to the current market environment, reducing turnover in illiquid phases.

