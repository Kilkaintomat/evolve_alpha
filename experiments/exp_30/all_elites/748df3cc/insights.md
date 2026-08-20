# Factor `748df3cc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ab9b9cc9`; explore=`d0adbe5d`; inspirations=`b65b2140`, `fb52ac52`

## Why this mutation
The current factor suffers from high signal turnover despite slow rank autocorrelation. I am reducing the smoothing window and introducing an intraday momentum jump component to improve responsiveness and capture faster microstructure alpha, while keeping the beta-residualization to maintain style neutrality.

## Insights used
- [turnover_reduction][harmful][high]
- [signal_refinement][beneficial][medium]

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 60 to 15 bars.** — High signal turnover (73.3) indicates the previous 60-bar window was too rigid for the market environment. Reducing this window improves signal agility and responsiveness, directly addressing the turnover penalty while maintaining rank stability.
2. **Added a short-term 5-bar return momentum component to the reversal signal.** — Integrating a faster return jump (5-bar) allows the factor to catch short-term microstructure anomalies that the existing long-term 60-bar reversal missed, improving the information horizon and predictive power.

