# Factor `455ac800` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ac45ba5`; explore=`7aa3d0c9`; inspirations=`08b9a653`, `766924ba`

## Why this mutation
The parent program suffers from excessive turnover (125.0) and high turnover costs, largely due to a fast 5-day EMA and a noisy multiplicative interaction. I am introducing stronger 60-day smoothing, replacing multiplicative interactions with additive Z-scored components to improve cross-sectional stability, and widening the liquidity spread window to capture more robust anomalies.

## Insights used
- The signal turnover (125.0) is too high, leading to a large turnover penalty (0.312). Increase the EMA window from 5 to 20-40 to smooth the overnight gap and reduce churn.
- The factor currently combines two disparate signals (gap and spread) multiplicatively. Try an additive combination or rank-based weighting to improve cross-sectional stability and IC.

## Concrete changes from the parent
1. **Replaced multiplicative interaction of gap and illiquidity with additive Z-score combinations.** — Multiplicative interactions can lead to extreme values and high signal sensitivity; additive combinations of Z-scored signals ensure each component contributes proportionally to the cross-sectional ranking without dominating the signal space.
2. **Increased smoothing window for the gap signal from 5 to 60 days.** — Fast signals (5-day) captured noise and induced high churn. A 60-day EMA acts as an effective low-pass filter, aligning the signal's information horizon with the desired low-churn regime.

