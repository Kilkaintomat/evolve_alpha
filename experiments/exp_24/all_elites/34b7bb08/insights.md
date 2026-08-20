# Factor `34b7bb08` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7f355a96`; explore=`8536a484`; inspirations=`d47af0b4`, `ef7179eb`

## Why this mutation
The factor currently suffers from high autocorrelation and poor Martin ratio, indicating reliance on slow, potentially crowded momentum features. I am introducing abnormal volume as a new microstructure mechanism to capture intraday flow and shortening the beta-neutralization window to improve responsiveness and reduce noise-induced drawdowns.

## Insights used
- [strategy_mutation][harmful][high]
- [policy_bias_optimization][beneficial][medium]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Incorporated abnormal volume (current volume vs 60-day moving average) as an additional alpha component.** — Adding abnormal volume improves sensitivity to regime shifts and institutional participation, diversifying the alpha beyond pure price trend statistics which have become overly persistent.
2. **Reduced REGBETA estimation window from 60 to 30 days.** — Persistent signals coupled with slow beta-neutralization often introduce lagged noise; faster beta estimation ensures the residualization stays current with recently observed market risk factors.
3. **Increased the tanh regime filter threshold from 5.0 to 10.0.** — Sharpening the regime activation helps focus factor exposure on clearer market trends, potentially improving the recent-regime dominance and Martin ratio.

