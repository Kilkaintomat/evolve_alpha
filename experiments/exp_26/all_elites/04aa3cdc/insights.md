# Factor `04aa3cdc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bee5edcc`; explore=`45637f83`; inspirations=`41b2adb7`, `fbb84f6c`

## Why this mutation
Acting on high-severity turnover and consistency insights, I introduce an overnight gap component to improve signal decomposition and replace the static weightings with a volatility-adjusted dynamic synthesis. This balances trend-following with microstructure-based reversal, aiming to improve Martin recency and reduce turnover.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Incorporated an overnight gap return component (Open / Prior Close - 1) to supplement the existing trend and microstructure mechanisms.** — Overnight returns in the MOEX universe often exhibit distinct mean-reversion characteristics compared to intraday trends, allowing the factor to capture information missed by simple daily returns.
2. **Switched from fixed 0.7/0.3 weights to a volatility-scaled additive synthesis using normalized ZSCORE components.** — Replacing rigid weights with ZSCORE-based components allows the signal to naturally adapt to the cross-sectional distribution of each anomaly, reducing reliance on arbitrary hardcoded coefficients.

