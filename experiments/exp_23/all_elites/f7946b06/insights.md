# Factor `f7946b06` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`d32b8de0`; explore=`e7ca59a4`; inspirations=`bfa5593a`, `803d3fd0`

## Why this mutation
The current model exhibits high signal turnover, which hurts net fitness. By increasing momentum decay windows and integrating a more stable liquidity measure, we reduce noise and stabilize the rank-order, directly addressing the turnover regularizer penalty.

## Insights used
- turnover_reduction
- policy_bias_optimization
- 机制_innovation

## Concrete changes from the parent
1. **Increased momentum decay window from 120 to 252 bars.** — Longer-horizon trend estimation reduces high-frequency churn and aligns the signal with more persistent structural drivers, effectively lowering annual signal turnover.
2. **Implemented Volume-Price Correlation as a liquidity-flow feature.** — Replacing the noisy raw VWAP divergence with a 20-bar correlation between returns and turnover captures meaningful institutional information flow with less sensitivity to transient price spikes.
3. **Standardized normalization using adaptive volatility scaling.** — Using a more robust volatility proxy prevents high-volatility names from dominating the cross-sectional ranking, improving the quality of the rank-ordering.

