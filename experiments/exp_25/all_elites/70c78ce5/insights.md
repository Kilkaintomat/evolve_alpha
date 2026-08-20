# Factor `70c78ce5` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8a49ffde`; explore=`77a86814`; inspirations=`174630f9`, `8f448826`

## Why this mutation
I synthesized the robust price-volume correlation mechanism from the parent with a new, reactive overnight-gap-to-intraday-range decomposition to improve the signal's predictive edge and reduce turnover. By introducing a decay-weighted smoothing and cross-sectional rank-residual normalization, I addressed the turnover and consistency issues identified in the insights.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_diversification

## Concrete changes from the parent
1. **Implemented overnight-to-intraday price action decomposition with liquidity-conditioned volume smoothing.** — Overnight gaps capture information not fully priced in, while intraday range provides volatility context; combining these minimizes noise and improves signal stability, addressing the poor IC consistency of the original model.
2. **Replaced short-window raw correlation with long-window decay-weighted rank interactions.** — This reduces signal chatter (turnover optimization) and helps capture persistent microstructure trends, shifting the information horizon from a noisy 3-day window to a more stable structure.

