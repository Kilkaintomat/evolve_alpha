# Factor `a15de181` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d4c0ba1`; explore=`495e4c36`; inspirations=`9dad45b2`, `5770d541`

## Why this mutation
I am introducing a path-quality check via Parkinson volatility scaling and replacing the brittle ZSCORE-based liquidity gate with a more robust RANK-based non-linear transformation. This addresses the high signal turnover and poor Martin recency while maintaining the effective intraday drift signal.

## Insights used
- [strategy_mutation][fragile][high]
- [threshold_tuning][beneficial][medium]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Integrated a Parkinson volatility-scaling filter to penalize high-volatility, low-conviction regimes.** — This addresses the negative Martin recency by damping signals during periods of extreme idiosyncratic noise, improving the consistency of performance across regimes.
2. **Replaced ZSCORE-based liquidity gate with a non-linear RANK-based scaling using SIGNEDPOWER.** — ZSCORE often compresses values towards the mean; RANK-based scaling across the universe provides better differentiation and robustness to liquidity outliers, improving signal dispersion.

