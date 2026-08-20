# Factor `376be22a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b5d31997`; explore=`ae224fd1`; inspirations=`f70baf12`, `55b2198c`

## Why this mutation
I am merging the robust beta-neutral framework of the recent high-fitness parent with the liquidity-sensitive microstructure mechanisms from the underutilized parent. By introducing a non-linear SIGNEDPOWER transform and shortening the beta estimation window, I aim to improve the signal's information decay and responsiveness while retaining the desirable low-turnover characteristics.

## Insights used
- signal_component_weighting
- beta_residualization_check
- performance_bottleneck

## Concrete changes from the parent
1. **Shortened the beta estimation window for residualization from 120 to 60 days.** — The 120-day window was lagging in capturing current market beta regimes; a 60-day window improves the accuracy of the residual return calculation by reflecting more recent co-movement.
2. **Applied a non-linear SIGNEDPOWER(signal, 0.5) transformation to the raw alpha signal.** — This reduces the impact of extreme outliers in the signal components (spread, gap, trend quality), stabilizing the cross-sectional ranking and potentially improving rank_ic consistency.
3. **Re-weighted the signal components (cs_spread, gap, dist_high) to optimize predictive power.** — Adjusting the weights to prioritize dist_high and gap return addresses the low rank_ic observed in the recent parent, creating a more balanced contribution from price-based anomalies.

