# Factor `b9d18469` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b3408238`; explore=`f325dd65`; inspirations=`3f84371b`, `ed3d1035`

## Why this mutation
The previous high-turnover strategy failed due to signal decay; I replaced the fast reversal component with a robust Amihud-based liquidity-risk factor and introduced a longer-term trend following component to stabilize the signal. This hybridizes successful trend-following momentum with new microstructure-aware liquidity risk gating to improve recency-weighted fitness.

## Insights used
- turnover_optimization
- strategy_mutation
- new_mechanism

## Concrete changes from the parent
1. **Replaced short-term turnover-prone reversal with a liquidity-risk factor based on Amihud shocks.** — High churn was driven by noisy short-term reversals; shifting to an Amihud-based metric captures structural liquidity distress rather than micro-price oscillation, reducing turnover regularizer impact.
2. **Increased signal aggregation window and added a longer-term trend decay component.** — Improving information horizon reduces execution cost sensitivity (3bp per trade), helping align the signal responsiveness with institutional holding periods.

