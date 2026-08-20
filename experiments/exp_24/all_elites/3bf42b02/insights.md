# Factor `3bf42b02` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`d47af0b4`; explore=`8101589d`; inspirations=`8536a484`, `884b8c6a`

## Why this mutation
The parent factor exhibits high turnover and high rank autocorrelation, indicating excessive smoothing combined with signal churn. By replacing the blunt 60-day DECAYLINEAR smoothing with a more responsive 30-day TS_MEAN and incorporating a volatility-adjusted momentum core, we maintain the alpha signal's responsiveness while reducing turnover costs.

## Insights used
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced the 60-day DECAYLINEAR smoother with a 30-day TS_MEAN and added a volatility-adjusted momentum component.** — High turnover metrics suggested that the long smoothing window was causing lag that the optimizer was fighting against; moving to a shorter window improves responsiveness, while adding volatility-adjusted momentum helps refine the signal alpha quality.
2. **Refined the regime mask by moving from a hard binary sign to a continuous tanh scaling factor.** — Hard thresholds introduce discontinuities that degrade rank IC; continuous scaling allows for more nuanced participation in market trends.

