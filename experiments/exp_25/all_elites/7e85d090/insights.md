# Factor `7e85d090` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4a4408bd`; explore=`62ab01e9`; inspirations=`72be62d8`, `4c8f9dec`

## Why this mutation
I am replacing the overly linear tanh-based volume-price interaction with a non-linear cross-sectional volume-volatility interaction to capture liquidity exhaustion and reducing the smoothing window to lower turnover while increasing signal robustness. These changes leverage identified bottlenecks in signal decay and turnover, shifting the strategy toward a more persistent structural liquidity anomaly.

## Insights used
- turnover_optimization
- alpha_interaction
- information_decay

## Concrete changes from the parent
1. **Replaced linear summation of signals with cross-sectional volatility-weighted interaction.** — By scaling price pressure by relative abnormal volume before ranking, we isolate liquidity-exhaustion events instead of capturing static momentum, which reduces noise and style crowding.
2. **Reduced smoothing window from 63-bar DECAYLINEAR to 40-bar EMA.** — Shortening the window improves the responsiveness of the signal to decay, while switching to EMA provides a more stable recursive decay profile that helps mitigate the observed high turnover.

