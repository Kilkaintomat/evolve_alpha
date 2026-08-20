# Factor `64e2198e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d9e84b37`; explore=`7cb3e1ce`; inspirations=`7f3a48da`, `e9adc88b`

## Why this mutation
I integrated a liquidity-adjusted microstructure signal by combining VWAP deviation with a volume-shock-normalized flow proxy, while simultaneously lengthening the decay window to 60 days to stabilize rank autocorrelation and lower the turnover penalty. This addresses the high turnover of the parent while maintaining its positive mechanics.

## Insights used
- [turnover_regularization][harmful][high]
- [new_mechanism][beneficial][high]
- [signal_structure][beneficial][low]

## Concrete changes from the parent
1. **Increased the primary decay window from 20 to 60 days to dampen short-term noise and reduce signal churn.** — High annual turnover (68.8) was leading to a significant fitness penalty; longer decay windows improve signal persistence and align with the optimal low-turnover regime.
2. **Replaced raw volume in the flow correlation with a normalized volume-shock measure (current volume / 60-bar mean).** — Normalizing by the 60-bar volume average accounts for heterogeneous liquidity regimes, allowing the factor to better isolate abnormal flow intensity.
3. **Combined VWAP-deviation microstructure with an overnight gap component, gated by the volume-shock-adjusted flow conviction.** — Multiplicative gating ensures that the intraday and overnight price discovery signals are only active when confirmed by persistent liquidity flow, enhancing the RankIC.

