# Factor `327c0a0e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d000a747`; explore=`6b616117`; inspirations=`01817655`, `e80729ee`

## Why this mutation
The current factor suffers from high turnover and low IC due to aggressive, unweighted component summation and rigid outlier clipping. I am introducing a liquidity-weighted mechanism and a smoother, risk-adaptive scaling to improve signal persistence and reduce turnover-related friction.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [threshold_tuning][rigid][low]

## Concrete changes from the parent
1. **Introduce an Amihud-style liquidity filter to the factor construction.** — High transaction costs penalize net performance; by penalizing illiquid names (high Amihud), the book focuses on names where the alpha signal is more likely to be captured net of slippage, which will improve the Sharpe ratio.
2. **Replace static clipping with a dynamic quantile-based winsorization.** — Static +/- 3 sigma clipping is rigid to changing market volatility regimes; quantile-based clipping (e.g., [0.05, 0.95]) adapts the signal distribution to current market conditions, reducing tail noise.

