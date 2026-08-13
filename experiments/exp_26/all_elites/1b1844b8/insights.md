# Factor `1b1844b8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ac45ba5`; explore=`7aa3d0c9`; inspirations=`08b9a653`, `73319f37`

## Why this mutation
The parent program suffers from excessive signal turnover and a noisy gap signal. By increasing the EMA smoothing window and incorporating Parkinson range vol to refine the quality of the overnight gap, we can substantially reduce churn and improve signal-to-noise, aligning with the observed lineage improvements.

## Insights used
- The signal turnover (125.0) is too high, leading to a large turnover penalty (0.312). Increase the EMA window from 5 to 20-40 to smooth the overnight gap and reduce churn.
- Incorporate intraday price-range dynamics (Parkinson range) to refine the risk-adjusted quality of the gap signal.
- Try an additive combination or rank-based weighting to improve cross-sectional stability and IC.

## Concrete changes from the parent
1. **Increased EMA window for overnight gap smoothing from 5 to 40 bars.** — High turnover (125.0) heavily penalizes net fitness; longer window smoothing suppresses noise and reduces transaction churn.
2. **Incorporated a Parkinson range volatility term to weight the gap signal.** — Standard overnight gap signals are noisy; incorporating intra-day volatility (Parkinson range) allows the factor to downweight signals generated during high-volatility environments which are less predictable.
3. **Switched from multiplicative Gap*Spread interaction to additively weighted ranking.** — Multiplicative signals can create extreme outliers; additive ranking stabilizes the signal across the cross-section and improves RankIC.

