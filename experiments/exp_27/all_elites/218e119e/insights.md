# Factor `218e119e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26eccb34`; explore=`0d26eac4`; inspirations=`372753ca`, `785dd1e3`

## Why this mutation
The signal was improved by normalizing individual components to prevent dominance, followed by a volatility-regime adaptive filter and a reduced decay window to improve responsiveness and ICIR. By integrating a contrarian term-structure comparison of Parkinson volatility, we better identify regime shifts while maintaining the structural integrity of the flow-volume-gap logic.

## Insights used
- The signal is too stable (autocorr 0.997), leading to high ic_decay_horizon (39.7). Reduce DECAYLINEAR window from 90 to 20-30 to increase signal responsiveness and improve rank_icir.
- The composite signal (flow + gap) * abnormal_vol / vol_adj mixes different scales. Normalize individual components (RANK or ZSCORE) before summation to prevent one term from dominating the cross-section.
- Parkinson volatility uses a 30-day window. Introduce a term-structure comparison (e.g., ratio of 5-day to 60-day Parkinson vol) to capture volatility regime shifts as a contrarian signal.

## Concrete changes from the parent
1. **Component-wise normalization using RANK before summation.** — Normalizing individual signal components ensures that high-magnitude features do not dominate the final factor, leading to a more balanced cross-sectional ranking.
2. **Adaptive regime filtering via term-structure comparison of Parkinson volatility.** — Integrating the ratio of short-term to long-term volatility captures regime shifts and acts as a contrarian filter, helping to stabilize the B2 book against sudden vol spikes.
3. **Reduced temporal smoothing window from 90 to 25.** — Reducing the DECAYLINEAR window improves signal responsiveness and IC decay, directly addressing the low IC_tstat identified in lineage.

