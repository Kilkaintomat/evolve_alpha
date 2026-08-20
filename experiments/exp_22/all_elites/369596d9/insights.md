# Factor `369596d9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cefdba34`; explore=`a663b3c6`; inspirations=`a7f8ebad`, `79ab49bb`

## Why this mutation
Acting on the harmful turnover insights, I am replacing the excessive 252-day EMA components with 500-day windows to enforce persistence and reduce churn. I am simultaneously introducing a cross-sectional lead-lag correlation mechanism to capture spillover effects as a new source of alpha.

## Insights used
- [strategy_mutation][harmful][high]: High turnover (213.0) significantly penalizes fitness (0.350). Autocorrelation (0.434) is too low. Shift to slower, more persistent signals by increasing EMA lookback windows from 252 to 500+.
- [mechanism_design][beneficial][high]: Add a cross-sectional lead-lag component using CORR(ret, mkt_ret.shift(1), 60) to capture spillover effects, as current residual-momentum approaches are saturated.

## Concrete changes from the parent
1. **Increased EMA lookback windows from 252 to 500 in the trend and absolute momentum components.** — This change enforces signal persistence, significantly reducing the RankIC churn and lowering the turnover regularizer penalty, which was identified as a major fitness drag.
2. **Introduced a cross-sectional lead-lag spillover factor using 60-day rolling correlation of returns with lagged market returns.** — This provides a novel, non-momentum alpha source by capturing how individual stocks respond to market information flows, addressing the saturation of standard residual-momentum models.

