# Factor `9b5cb58a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`268c61e7`; explore=`174630f9`; inspirations=`011484b2`, `1d57894b`

## Why this mutation
I am addressing the harmful signal turnover and rigidity observed in the parent by introducing a 60-bar EMA to smooth the microstructure signal and by incorporating a multi-day trend component to enhance the decay horizon. These changes preserve the established liquidity-based mechanism while robustifying it against high-frequency noise and improving alignment with the model's desired persistence characteristics.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_refinement][rigid][high]
- [statistical_robustness][fragile][medium]

## Concrete changes from the parent
1. **Increased signal smoothing and introduced a multi-day trend component; specifically switched from 10-bar to 60-bar EMA for the microstructure signal and added a 20-day return momentum term.** — Increasing the EMA window directly addresses the excessive turnover penalty, while the addition of a trend component mitigates the decay horizon issues associated with pure microstructure noise, helping the signal persist over the T+1 execution lag.
2. **Replaced ZSCORE with RANK for cross-sectional normalization.** — RANK is more robust to outlier values in liquidity and price metrics, which improves the stability of the long-only book ranking and reduces the impact of extreme cross-sectional noise.

