# Factor `68688d90` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`66b503d3`; explore=`91deef92`; inspirations=`9f51479c`, `d740ca76`

## Why this mutation
I am introducing an orthogonalized microstructure signal by regressing overnight returns against recent mean-reversion trends to isolate independent information, while concurrently increasing the smoothing window to 250 bars to strictly address the turnover penalty. The integration of volume-weighted liquidity scaling further stabilizes the ranking in regime-shifting markets.

## Insights used
- Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- The current mechanism combines idiosyncratic reversal and overnight gaps linearly. Explore an orthogonalized approach: regress the gap on the reversal and use the residual to add independent information.
- Liquidity pressure (vwap/price) is a good mechanism but currently static. Introduce a dynamic interaction with volume-weighted turnover (turnover / TS_MEAN(turnover, 60)) to detect abnormal liquidity exhaustion.

## Concrete changes from the parent
1. **Implemented orthogonalized alpha components via REGBETA residualization and increased smoothing duration.** — Orthogonalizing the overnight gap against the mean-reversion trend prevents signal redundancy, while increasing the smoothing window (DECAYLINEAR) directly reduces churn and turnover costs, addressing the primary drag on fitness.
2. **Added dynamic liquidity scaling using relative turnover as a multiplier.** — Normalizing the signal by relative turnover (turnover / TS_MEAN(turnover, 60)) ensures that the alpha is dampened during periods of abnormal liquidity exhaustion, where execution risk is highest.

