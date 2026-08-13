# Factor `b39afd85` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9d3a1c6f`; explore=`9513518b`; inspirations=`0b6eb808`, `a72fdc76`

## Why this mutation
I am replacing the binary regime filter with a continuous sigmoid mapping on the FX trend to reduce signal volatility, while introducing a volatility-adjusted momentum term to enhance signal persistence. These changes address the reported low RankIC and rigid regime transitions by creating a more nuanced, risk-aware mechanism.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_tuning][rigid][medium]
- [strategy_mutation][neutral][medium]

## Concrete changes from the parent
1. **Replaced binary regime filter (np.sign) with a continuous sigmoid (tanh) mapping of the USDRUB trend.** — Binary regime filters cause abrupt, noisy shifts in factor ranking. A tanh-based continuous mapping allows for smoother regime transition, reducing factor churn and improving IC stability.
2. **Incorporated volatility-adjusted momentum by dividing returns by their 20-day rolling standard deviation (TS_STD).** — Pure momentum (return) is noisy and often captures volatility-driven outliers. Volatility-adjustment scales the signal by risk, focusing on persistent, high-quality trends, leading to improved RankIC.

