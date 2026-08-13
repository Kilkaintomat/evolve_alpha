# Factor `8defc40a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ce2197e`; explore=`1d125e63`; inspirations=`def4d358`, `c3e8b9b7`

## Why this mutation
I synthesized the momentum-tracking capability of the high-fitness parent with a robust microstructure-based liquidity mechanism to stabilize the signal. By replacing the noisy macro-tilt with a VWAP-deviation signal and applying a decay-weighted smoothing window, I reduced turnover while capturing more persistent microstructure frictions.

## Insights used
- [mechanism_discovery][beneficial][high]
- [turnover_optimization][fragile][medium]
- [signal_horizon][fragile][medium]

## Concrete changes from the parent
1. **Integrated a VWAP-close divergence signal as a proxy for microstructure price pressure.** — VWAP deviations provide a cleaner measure of liquidity-driven price positioning than raw returns, allowing the factor to distinguish between fundamental momentum and order-flow-induced noise, which stabilizes the signal against market volatility.
2. **Replaced simple EMA smoothing with DECAYLINEAR for better recency-weighted signal persistence.** — DECAYLINEAR reduces signal latency compared to simple moving averages while still dampening the high-frequency turnover that previously degraded fitness, leading to a more consistent rank-based signal.

