# Factor `fbc06123` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eaa1a380`; explore=`205a1a5f`; inspirations=`011484b2`, `174630f9`

## Why this mutation
The signal integrates overnight return gaps with VWAP-deviation pressure to capture microstructure inefficiencies. By applying a non-linear log-transformation and a decay-weighted smoothing, the mechanism stabilizes the ranking and reduces noise without increasing turnover.

## Insights used
- [new_mechanism][beneficial][high]
- [mechanism_design][beneficial][high]
- [threshold_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Introduced overnight gap component as a conditioning factor for microstructure pressure; specifically calculated (open / prev_close - 1) and multiplied it with the VWAP deviation.** — Overnight information diffusion often contains orthogonal alpha to intraday volume-weighted signals; combining these improves the signal's ability to identify meaningful price pressures.
2. **Replaced simple mean smoothing with a non-linear outlier dampener and decay-weighted windows; specifically used SIGN(x) * LOG(ABS(x)+1) and a shorter DECAYLINEAR(20).** — Outlier dampening prevents extreme price-pressure spikes from skewing the cross-sectional rank, while decay-weighting prioritizes recent information to improve signal responsiveness.

