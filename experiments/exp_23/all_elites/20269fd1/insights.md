# Factor `20269fd1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e7ca59a4`; explore=`b7dfa499`; inspirations=`bfa5593a`, `7db9a610`

## Why this mutation
The current factor suffers from high turnover and style correlation due to over-reliance on 252-day momentum. By introducing a volume-price correlation signal to detect institutional conviction and scaling the residual momentum more dynamically, we aim to improve signal quality and reduce redundant momentum-driven turnover.

## Insights used
- strategy_mutation
- turnover_reduction
- threshold_tuning

## Concrete changes from the parent
1. **Introduced a volume-price interplay mechanism (Volume-Return Correlation) to detect institutional conviction.** — Volume-price correlation provides a signal of directionality and conviction that is structurally distinct from raw momentum, helping to lower style correlation and identify high-conviction trends early.
2. **Switched from a static FX-volatility regime filter to an adaptive non-linear scaling for regime stability.** — Non-linear scaling prevents volatility noise from overwhelming the signal during calm periods while maintaining risk-adjusted constraints during shock episodes.

