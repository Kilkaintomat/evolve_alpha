# Factor `05b7d4eb` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`7163e5d4`; explore=`ea667da2`; inspirations=`e46f4fbc`, `9333400d`

## Why this mutation
The current factor suffers from high signal turnover (77.1) and an aggressive decay window (8 bars) that hurts the turnover regularizer. I am refining the decay window to 21 bars to stabilize ranking churn and replacing the arbitrary weights with a dynamic, volatility-adjusted cross-sectional weighting scheme to improve the signal-to-noise ratio.

## Insights used
- The signal combines multiple anomalies (momentum, spread, gap, volume divergence). The turnover is high (77.1). Reducing the reliance on noisy components will lower turnover and improve the RankICIR, which is currently 0.206.
- The 8-bar DECAYLINEAR in the final step is too aggressive, contributing to high signal turnover. Lengthening this window to 21 bars will stabilize the ranking and reduce the 0.193 turnover penalty.

## Concrete changes from the parent
1. **Lengthened the final signal smoothing window from 8 to 21 bars.** — This stabilizes the cross-sectional ranking and reduces the annual turnover of the book, directly lowering the turnover regularizer which was previously inflated.
2. **Replaced fixed coefficient weights with volatility-adjusted inverse-scaling.** — By scaling component anomalies (momentum, gap, spread) by their inverse realized volatility (Parkinson range), the factor avoids over-allocating to noisy microstructure components during volatile periods.

