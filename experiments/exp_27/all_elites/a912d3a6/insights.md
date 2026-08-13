# Factor `a912d3a6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3ee71a4b`; explore=`26c8fbbf`; inspirations=`731c41a7`, `aedaa0f4`

## Why this mutation
The mutation addresses the high turnover and noise issues of the parent by replacing the short-term VWAP divergence with a volume-weighted trend persistence signal and increasing the decay window. This strategy leverages the beneficial insight of turnover reduction and microstructure-based persistence to improve long-term signal quality.

## Insights used
- [turnover_optimization] (harmful) (high)
- [strategy_mutation] (beneficial) (high)
- [feature_engineering] (beneficial) (medium)

## Concrete changes from the parent
1. **Increased the signal decay window from 10 to 60 bars to reduce signal churn and enhance persistence.** — High turnover drives excessive regularizer penalties; extending the memory of the signal via DECAYLINEAR (60) forces the mechanism to prioritize long-term trends over transient microstructure noise.
2. **Integrated a volume-price trend interaction and overnight gap component.** — Combining the overnight gap (open - prev_close) with volume-weighted price pressure captures institutional flow-based information that is more persistent than simple intraday VWAP divergence.

