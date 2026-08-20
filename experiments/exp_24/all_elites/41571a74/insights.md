# Factor `41571a74` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e64dbcc5`; explore=`5bcf9b99`; inspirations=`9058fe78`, `926bd9cd`

## Why this mutation
The current alpha suffers from high turnover and weak signal distinctiveness. I am replacing the standard residual calculation with a liquidity-adjusted price-volume divergence feature and optimizing the regime mask to be more reactive using shorter, volatility-adaptive windows.

## Insights used
- turnover_optimization
- alpha_refining
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced REGBETA-based idiosyncratic return with a liquidity-risk adjusted price-volume divergence feature.** — Amihud-style ratios and volume-price correlations capture microstructure leakage better than pure beta-neutralization, which is often noisy in high-volatility regimes.
2. **Shifted regime mask from a long-horizon EMA crossover to a shorter-horizon volatility-normalized trend measure.** — Reactive regime masks reduce signal lag, allowing the factor to abstain or reduce exposure during market stress more effectively.

