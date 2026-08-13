# Factor `6f52c78b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3075352a`; explore=`8216f0c1`; inspirations=`41b2adb7`, `41babfed`

## Why this mutation
The current factor suffers from high turnover and inconsistent recent performance. I introduced a non-linear liquidity scaling and a macro-regime gate based on USDRUB to improve signal robustness and reduce the turnover regularizer penalty.

## Insights used
- [turnover_reduction]
- [strategy_mutation]
- [mechanism_refinement]

## Concrete changes from the parent
1. **Replaced linear RANK-based Amihud liquidity scaling with non-linear inverse scaling.** — Linear ranking dilutes the impact of extreme liquidity shocks, which often signal genuine regime shifts; non-linear scaling preserves the cross-sectional dispersion in liquidity metrics, allowing the factor to better differentiate stocks by liquidity-risk.
2. **Integrated a macro-regime filter using 20-day USDRUB trend.** — Integrating macro-contextual data helps filter out signals that are mere consequences of FX-driven market volatility, improving consistency across different macro regimes and boosting Martin_recency.
3. **Extended the DECAYLINEAR smoothing window to 252 days.** — Increasing the memory window significantly reduces signal churn and turnover costs, which currently penalize the net_pnl severely; this aligns with the need for a more persistent, lower-turnover ranking.

