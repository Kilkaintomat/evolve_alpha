# Factor `12325c0d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7dd1a8e7`; explore=`b0f0d55b`; inspirations=`15b90b7b`, `4bfed465`

## Why this mutation
Increased signal responsiveness by replacing the sluggish 21-day smoothing with a more dynamic 10-day EMA to improve recency-weighted RankIC. Introduced a cross-sectional lead-lag mechanism by correlating residual returns with lagged market returns, diversifying the alpha source beyond static momentum.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the 21-day DECAYLINEAR smoothing with a 10-day EMA to enhance signal recency.** — The previous smoothing (21 days) was excessively sluggish, causing a high rank autocorrelation (0.981) that captured noise rather than information. A shorter EMA improves the reaction to recent alpha-generating events.
2. **Integrated a lead-lag residual component using correlation with lagged market returns.** — Diversifying the momentum logic with cross-sectional lead-lag signals helps capture information diffusion, reducing reliance on pure residual momentum and lowering style correlation with stagnant momentum models.

