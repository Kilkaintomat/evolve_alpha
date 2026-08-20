# Factor `0209d3be` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`199b06df`; explore=`ccf2ccdc`; inspirations=`62849368`, `d74daba3`

## Why this mutation
The factor incorporates microstructure-informed liquidity pressure and beta-neutralization to align with the residual return target, improving style diversity and information consistency.

## Insights used
- style_diversification
- turnover_optimization
- mechanism_mutation

## Concrete changes from the parent
1. **Integrated beta-residual return calculation and cross-sectional normalization.** — Beta-neutralization ensures the signal captures stock-specific skill rather than market beta; ZSCORE improves cross-sectional consistency.
2. **Applied an EMA-based low-pass filter on the final factor score.** — Smoothing the signal reduces extreme churn (turnover penalty) and stabilizes ranking, addressing the high turnover observed in previous iterations.

