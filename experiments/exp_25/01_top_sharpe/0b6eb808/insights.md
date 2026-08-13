# Factor `0b6eb808` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6d3028d5`; explore=`2421d9d8`; inspirations=`8a49ffde`, `b5a081c4`

## Why this mutation
The existing 180-day smoothing (DECAYLINEAR) effectively caused massive signal inertia and high rank autocorrelation. By reducing the smoothing window to 40 days and introducing an additive combo of liquidity and directional macro-regime signals, we improve both responsiveness to shocks and cross-sectional signal health.

## Insights used
- [strategy_mutation][harmful][high]: The factor has a very high rank autocorrelation (0.997), indicating excessive inertia. The 180-day DECAYLINEAR is too smooth, masking signal evolution and hurting ICIR. Reduce decay window to 20-60 days.
- [strategy_mutation][beneficial][high]: The alpha integration product of four components creates unintended scaling issues. Use additive combination with cross-sectional ZSCORE for each component to prevent one term from dominating the rank.

## Concrete changes from the parent
1. **Replaced the 180-day DECAYLINEAR smoothing with a more responsive 40-day window to reduce rank autocorrelation.** — High inertia was identified as a primary failure mode; reducing the decay window forces the factor to reflect recent price/volume mechanics rather than long-term historical averages.
2. **Transitioned from product-based to additive signal combination using standard ZSCORE components.** — Multiplicative factors often lead to extreme scaling issues and dominance by a single variable; additive combination allows balanced contributions from liquidity, momentum, and macro inputs.
3. **Simplified macro sensitivity to a directional momentum term using USDRUB returns.** — Correlation-based macro shifts are often noisy and unstable; directional daily returns provide a cleaner, more reactive signal for macro-regime conditioning.

