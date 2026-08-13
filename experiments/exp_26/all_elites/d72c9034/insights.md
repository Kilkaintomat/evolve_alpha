# Factor `d72c9034` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b15fd766`; explore=`543d3c15`; inspirations=`3a45e369`, `e57d9481`

## Why this mutation
I am diversifying the momentum-heavy signal by introducing an overnight gap return component and replacing raw volatility scaling with a rank-based ZSCORE, which improves distributional robustness. To address the turnover penalty identified in the lineage, I am applying a DECAYLINEAR smoothing to the final signal, which will increase rank autocorrelation and reduce churn.

## Insights used
- [style_convergence][harmful][high]
- [turnover_optimization][beneficial][high]
- [mechanism_diversification][beneficial][high]

## Concrete changes from the parent
1. **Incorporated an overnight gap return component (Open - Previous Close) to the alpha signal.** — This exploits microstructure patterns independent of daily residual momentum, introducing a new mechanism that reduces the model's reliance on saturated momentum styles.
2. **Replaced raw Parkinson volatility scaling with a cross-sectional ZSCORE distribution and applied DECAYLINEAR to the final signal.** — Standardizing signal components improves distributional robustness, while DECAYLINEAR smoothing increases the signal's information persistence, directly addressing the excessive turnover penalty (signal_turnover_ann).

