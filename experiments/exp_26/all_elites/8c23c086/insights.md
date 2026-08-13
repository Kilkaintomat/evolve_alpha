# Factor `8c23c086` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c3628a96`; explore=`b46e361e`; inspirations=`dfd77f5a`, `b7278695`

## Why this mutation
Increased signal persistence by extending decay windows and introduced a structural liquidity mechanism to reduce style correlation with momentum. These changes target the identified high turnover and style-cloning issues to improve risk-adjusted returns.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Extended smoothing and decay windows from 60/120 to 252 days to improve signal persistence and reduce turnover.** — High turnover (125.3) was penalizing fitness; longer-term decay windows filter out noise and capture structural alpha, reducing churn and improving the regularized net PnL.
2. **Integrated an Amihud illiquidity proxy as an additional structural component to dampen signals in illiquid names.** — High style correlation with momentum indicated a need for structural alpha; Amihud liquidity adds a distinct microstructure dimension that improves risk-adjusted returns and reduces correlation to pure momentum.

