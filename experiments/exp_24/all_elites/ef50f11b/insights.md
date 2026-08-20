# Factor `ef50f11b` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`202d22cd`; explore=`3e9ffc0c`; inspirations=`bf364aff`, `48160e3e`

## Why this mutation
The parent had excessive signal turnover and a poor Martin ratio due to aggressive decay settings and sensitive regime masks. I have stabilized the signal by increasing the decay windows to force longer information horizons and replaced the saturated Tanh regime mask with a linear, volatility-weighted trend component to preserve factor consistency.

## Insights used
- Increase DECAYLINEAR windows to 200/60 for stability.
- The Martin ratio (-4.55) indicates inconsistent performance across time. Introduce a 252-day lookback volatility-adjusted weighting for the trailing components to prioritize consistent regimes over the whole history.
- Use a more gradual scaling function or smaller coefficient.

## Concrete changes from the parent
1. **Increased decay windows to 200/60 and replaced non-linear Tanh regime scaling with linear volatility-normalized macro trends.** — Extending the decay windows reduces chattering and forces the model to capture longer-term structural biases instead of transient noise, which directly addresses the high signal turnover and improves long-term consistency.
2. **Integrated a 252-day volatility-adjustment factor into the alpha blending.** — Normalizing components by their long-term volatility prevents individual signals from dominating the cross-section during short-lived spikes, which improves the Martin ratio and reduces drawdowns.

