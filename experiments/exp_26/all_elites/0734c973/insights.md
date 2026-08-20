# Factor `0734c973` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`081dcb19`; explore=`2a91a6ad`; inspirations=`55bc28fd`, `1daa1e2c`

## Why this mutation
This mutation preserves the proven Parkinson volatility gate and microstructure reversion logic while addressing the high turnover penalty by increasing the momentum decay window and introducing a liquidity-aware turnover filter. These changes strengthen signal consistency, improve Martin_recency, and reduce the turnover regularizer penalty.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_discovery][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Increased signal decay duration and introduced a dynamic liquidity filter; specifically, set decay to 180 bars and filtered signals using a 60-day relative turnover ratio.** — Increasing the decay window significantly lowers signal churn and reduces the turnover penalty, which was identified as a major fitness drain. The liquidity filter ensures the signal is only active when trading volume is meaningful relative to the past 60 days, improving signal conviction.
2. **Introduced a non-linear threshold-based volatility gate; switched from linear ranking to a power-based scaling (1 / (1 + vol^2)) for the Parkinson volatility component.** — Linear scaling was insufficient to curb high-volatility regimes. A power-based gate aggressively penalizes extreme volatility, helping to protect the book from sharp drawdowns and improving Martin_recency.

