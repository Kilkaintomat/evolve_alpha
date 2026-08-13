# Factor `f03adbcc` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0b6eb808`; explore=`3950e125`; inspirations=`2f216b10`, `2570b99c`

## Why this mutation
I am combining the liquidity-volatility interaction from Inspiration 1 with the price-pressure mechanism of the current parent, while integrating a volume-price correlation term to improve the alpha signal quality. This addresses the high turnover of the parent while exploiting the proven effectiveness of volatility-normed pressure signals.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Increased signal smoothing by switching to a 60-day EMA and introduced a Parkinson range volatility normalization.** — The previous high-churn signals were penalized by the turnover regularizer. Smoothing significantly reduces churn, while normalizing price-pressure signals by Parkinson volatility helps focus on stable, high-conviction trends.
2. **Integrated an abnormal volume multiplier into the signal construction.** — Volume-price correlation serves as a conviction filter; scaling signals by abnormal volume ensures the alpha is concentrated in assets experiencing meaningful liquidity-driven interest, consistent with successful mechanisms in the archive.

