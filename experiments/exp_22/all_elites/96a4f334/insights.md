# Factor `96a4f334` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`451aef62`; explore=`f33cc73f`; inspirations=`1870ab1e`, `f7273b8f`

## Why this mutation
This model integrates an overnight return gap mechanism and a macro-conditioned beta-residual trend to move away from crowded momentum clones. By replacing the noisy Parkinson dampener with a volatility-weighted signal combination, the mechanism targets more robust idiosyncratic alpha while maintaining stability via longer EMA windows.

## Insights used
- strategy_mutation
- alpha_factor_expansion

## Concrete changes from the parent
1. **Introduced an overnight gap component (Open/Close ratio) to capture microstructure effects.** — Overnight price discovery often contains independent alpha compared to daytime residual momentum; this adds an orthogonal mechanism to the ranking.
2. **Transitioned to a macro-conditioned trend signal using USDRUB interaction with beta-residual returns.** — Conditioning momentum on macro-regime trends helps filter out risk-on/risk-off regimes, improving reliability in MOEX-specific market phases.
3. **Replaced the Parkinson-based volatile dampener with a simpler inverse-volatility weighting for the composite factor.** — Replacing noisy, non-linear volatility scaling with more standard inverse-variance weighting reduces churn and improves factor RankIC consistency.

