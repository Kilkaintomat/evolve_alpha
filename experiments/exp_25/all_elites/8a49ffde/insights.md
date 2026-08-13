# Factor `8a49ffde` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3a2d0cf8`; explore=`79e71138`; inspirations=`deddb5cc`, `f7855849`

## Why this mutation
This model addresses high turnover and persistent signal bias by replacing short-window price-level trends with a longer-horizon (60-day) decay-linear volume-price interplay. By using DECAYLINEAR to weight volume-price interaction, we stabilize the signal (reducing turnover) while introducing exogenous market regime conditioning through USDRUB trend interaction.

## Insights used
- strategy_mutation
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced simple 20-bar lookback for volume-weighted momentum with a 60-bar DECAYLINEAR volume-price correlation.** — Extending the window to 60 bars and using decay prevents the over-reaction to short-term noise, directly targeting the high turnover penalties observed in the previous generation.
2. **Integrated an exogenous macro-tilt using the 60-day trend of USDRUB.** — Conditioning the alpha on the USDRUB exchange rate trend introduces regime-awareness, reducing reliance on pure equity-momentum and lowering stylistic correlation (niche diversification).

