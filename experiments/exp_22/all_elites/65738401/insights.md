# Factor `65738401` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0ec47482`; explore=`115f7c3c`; inspirations=`407b1085`, `70c33364`

## Why this mutation
The model strategy incorporates a multi-factor approach with regime-awareness and microstructure signals, but suffers from high turnover and regime-flipping noise. I have introduced a smoother, continuous regime-switching mechanism using tanh-transformed USDRUB trends and refined the lookback windows for trend and gap components to better match realized information decay horizons.

## Insights used
- [strategy_mutation] (beneficial) (high): The signal turnover (86.8) is high, significantly reducing net fitness. Increase the decay horizon for the trend and gap components (e.g., from 252d to 504d) to stabilize rankings and lower churn.
- [policy_bias_optimization] (fragile) (medium): The usd_regime multiplier is binary (SIGN). Replacing this with a continuous, decay-smoothed correlation or momentum measure would prevent abrupt signal flips and reduce noise in the factor composition.
- [strategy_mutation] (beneficial) (medium): The gap_signal uses a 252d DECAYLINEAR on a 20d volatility-adjusted gap. This is too long for a mean-reverting gap signal; shorten the decay window to 63d to capture localized price-gap exhaustion.

## Concrete changes from the parent
1. **Replaced binary regime-switching (SIGN) with a continuous, tanh-transformed USDRUB trend multiplier.** — Binary multipliers induce abrupt signal flips that manifest as high turnover; mapping trend momentum into a smooth [-1, 1] range via tanh provides a more responsive but gradual adaptation to macro shifts.
2. **Optimized lookback windows by increasing trend horizons (to 504d) and shortening gap-exhaustion decay windows (to 63d).** — Longer trend lookbacks prioritize persistent alpha over noisy short-term moves, while shortening gap-exhaustion windows allows the model to react appropriately to the transient nature of overnight price gaps.

