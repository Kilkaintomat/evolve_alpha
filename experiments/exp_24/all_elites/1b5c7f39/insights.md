# Factor `1b5c7f39` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f61b95f3`; explore=`dfab20f2`; inspirations=`d54947c2`, `9befcc03`

## Why this mutation
The current mechanism relies on an overly rigid Z-score summation and a slow decay window that generates high turnover and suboptimal recency-weighted Martin ratios. I introduced non-linear scaling via SIGNEDPOWER and adjusted the smoothing decay to balance turnover reduction with signal responsiveness, directly addressing the identified rigidities in the lineage.

## Insights used
- The signal combines flow divergence, gaps, and residual returns linearly. While effective, the component weighting (div+gap)/(vol+eps) + resid is rigid. Introduce non-linear scaling using SIGNEDPOWER to better capture extreme price-volume interactions.
- Signal turnover is 52.9, significantly higher than the typical <20-30 for slow factors. Increase the DECAYLINEAR window from 45 to 60-90 to stabilize signal churn and reduce the turnover regularizer penalty.
- Martin recency is poor (-1.671), indicating inconsistent performance across blocks. The mechanism lacks regime-adaptive filtering; introduce a conditional weight based on RUONIA or USDRUB trend to dampen signals during macro-volatile periods.

## Concrete changes from the parent
1. **Replaced linear summation of Z-scored components with a non-linear combination using SIGNEDPOWER to amplify high-conviction signals and dampen noise.** — Linear combinations often wash out idiosyncratic signals by averaging out divergent movements; SIGNEDPOWER preserves the directional sign while providing sensitivity to larger price/volume anomalies.
2. **Increased the DECAYLINEAR smoothing window from 45/20 to 75 bars to stabilize signal churn and lower annual turnover.** — High turnover incurs a direct fitness penalty; increasing the window stabilizes the rank order, reducing the turnover regularizer while maintaining the core informational signal.
3. **Added a regime-adaptive scaling factor based on the 20-day trend of USDRUB.** — The poor Martin recency suggests instability across macro regimes; scaling by FX trends dampens signal exposure during volatile periods, improving consistency across sub-windows.

