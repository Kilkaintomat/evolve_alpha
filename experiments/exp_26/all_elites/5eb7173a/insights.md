# Factor `5eb7173a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`742c3cb6`; explore=`fff1818e`; inspirations=`79743b89`, `003bceab`

## Why this mutation
The refined mechanism preserves the high-performing momentum volatility-liquidity gating while introducing a macro-regime filter to mitigate the recent martin_recency decline. By conditioning the signal on USDRUB trends, the model dampens exposure during unstable macro environments, addressing the identified policy bias.

## Insights used
- [turnover_regularization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [martin_recency_improvement][fragile][high]

## Concrete changes from the parent
1. **Introduced a macro-conditioning gate using USDRUB trend volatility.** — Adding a USDRUB-based regime filter helps the model reduce exposure during periods of heightened currency volatility, which often coincide with poor martin_recency performance. This macro-gate acts as a structural safety valve.
2. **Increased the DECAYLINEAR momentum window and liquidity smoothing.** — Expanding the window from 60 to 120 bars effectively reduces high-frequency noise and lowers signal turnover costs, directly addressing the turnover regularizer drag identified in the metrics.

