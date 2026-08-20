# Factor `8f4fdf29` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`545eb70b`; explore=`19b26c59`; inspirations=`1a3ad880`, `2313b27b`

## Why this mutation
I am introducing a faster volatility-adjustment component to improve drawdown management (martin_recency) and decoupling the overnight gap signal from the slower trend components. This retains the structural trend-following mechanism of the parent while adding reactivity to sudden market regime shifts.

## Insights used
- [strategy_mutation][beneficial][high]: Martin_recency is negative (-1.95), indicating poor drawdown management. The 252-day volatility adjustment is too slow. Introduce a faster 20-bar realized volatility component to penalize sudden price spikes immediately.
- [strategy_mutation][beneficial][medium]: RankIC is low (0.0104). The signal combination is likely washing out individual alphas. Isolate the overnight gap signal; it shows potential for high decay-horizon alpha if decoupled from the slower trend consistency.

## Concrete changes from the parent
1. **Incorporated a 20-bar realized volatility (TS_STD) scaling factor to provide immediate penalty for high-volatility regimes.** — The previous 252-day vol-adjustment was too sluggish to manage drawdowns effectively. A 20-bar window provides the necessary speed to de-risk the portfolio during spikey price action.
2. **Decoupled overnight gap signal from the blended trend factor to preserve its alpha signal.** — Blending high-frequency gap signals with slow-moving trend signals often cancels out the distinct information horizon of the gap. By processing them separately before ranking, we isolate their predictive power.

