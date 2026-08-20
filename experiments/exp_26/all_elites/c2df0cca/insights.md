# Factor `c2df0cca` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ac45ba5`; explore=`7aa3d0c9`; inspirations=`08b9a653`, `b69034f4`

## Why this mutation
The prior strategy suffered from extreme turnover (125.0) due to overly responsive, short-window microstructure signals. I introduced robust additive composite construction and significantly extended smoothing to enforce the slow-churn target, while diversifying the alpha signal with the recommended intraday Parkinson volatility term structure to maintain uniqueness.

## Insights used
- The signal turnover (125.0) is too high, leading to a large turnover penalty (0.312). Increase the EMA window from 5 to 20-40 to smooth the overnight gap and reduce churn.
- Current Overnight Gap relies on log return of open/close. Incorporate intraday price-range dynamics (Parkinson range) to refine the risk-adjusted quality of the gap signal.
- The factor currently combines two disparate signals (gap and spread) multiplicatively. Try an additive combination or rank-based weighting to improve cross-sectional stability and IC.

## Concrete changes from the parent
1. **Transitioned from multiplicative signal interaction to an additive ZSCORE-normalized framework.** — Multiplicative interactions between noisy microstructure metrics often create outliers that drive high turnover; additive combination preserves better cross-sectional ranking stability.
2. **Expanded the signal pipeline with a Parkinson volatility range term and increased EMA smoothing window to 40 days.** — Smoothing over 40 days forces the factor to capture persistent structural anomalies rather than noise, directly addressing the turnover penalty reported in the lineage.

