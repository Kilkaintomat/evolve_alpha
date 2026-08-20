# Factor `ebbd9cde` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`24897946`; explore=`5f9c05c9`; inspirations=`51d9f814`, `db9206d5`

## Why this mutation
I am shifting the mechanism away from pure overnight-gap momentum, which has shown negative RankIC, toward a volume-weighted reversal signal that incorporates price-volume interplay. By multiplying the overnight gap by the inverse of relative abnormal volume, I aim to penalize momentum in illiquid, high-noise settings, addressing the signal turnover issue while exploiting the reversal anomaly identified in the lineage.

## Insights used
- strategy_mutation
- turnover_regularization
- mechanism_design

## Concrete changes from the parent
1. **Integrated an abnormal volume multiplier into the overnight gap signal to differentiate between institutional-led gaps and noise-driven gaps; specifically multiplying gap by 1 / (1 + volume_zscore).** — High volume during an overnight gap often signals structural shift or institutional conviction, whereas low volume gaps are often noise-driven. By downweighting gap signals when relative volume is high, we can better identify mean-reverting opportunities versus momentum trends, potentially lowering style correlation and improving RankIC.
2. **Replaced the EMA smoothing with a DECAYLINEAR(90) filter to provide a longer information horizon.** — The current signal information decay horizon is too short (1.0 bar). By extending the decay window, we force the signal to look beyond immediate hourly noise, reducing unnecessary churn and aligning the factor with the T+1 execution lag constraints.

