# Factor `f7273b8f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b452be60`; explore=`e69fe96e`; inspirations=`6c934ec5`, `45ea9d4d`

## Why this mutation
The parent program suffers from extreme signal churn (turnover_reg 0.699, autocorr 0.033) which nullifies potential alpha. By introducing a 10-day decay-linear smoothing operator and incorporating Amihud liquidity-shock as a volatility-scaling mechanism, we simultaneously stabilize the signal and address the identified microstructure frictions.

## Insights used
- [turnover_reduction]
- [risk_management]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Introduced a 10-day DECAYLINEAR smoothing operator on the raw alpha signal to improve signal persistence and reduce turnover regularizer penalty.** — High turnover (autocorr 0.033) previously penalized the fitness heavily. Smoothing reduces the noise in daily rankings without sacrificing the core mean-reversion signal.
2. **Integrated an Amihud-based liquidity shock measure as a weighting component to penalize stocks with excessive illiquidity risk.** — The original model relied solely on simple volatility dampeners. Incorporating Amihud liquidity-shock allows the factor to distinguish between price movement driven by information and price movement driven by illiquidity.

