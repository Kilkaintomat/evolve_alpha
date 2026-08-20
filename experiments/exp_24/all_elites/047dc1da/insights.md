# Factor `047dc1da` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ec6ba8e`; explore=`8f4fdf29`; inspirations=`628f8741`, `ca907563`

## Why this mutation
The signal turnover is currently too high due to fast components. I will implement a volatility-weighted combination and extend the smoothing windows, while introducing a volume-price impact proxy to capture microstructure dynamics, thereby reducing churn and improving style diversification.

## Insights used
- strategy_mutation
- policy_bias
- mechanism_expansion

## Concrete changes from the parent
1. **Increase DECAYLINEAR smoothing windows from (120, 240) to (240, 480) to reduce signal churn.** — Longer decay horizons suppress transient noise and significantly lower the signal turnover, helping to meet the target of <10x annual gross turnover.
2. **Introduce Corwin-Schultz spread as a liquidity-impact proxy and combine it as a weight-adjusted component.** — Integrating microstructure price-impact measures adds a non-momentum source of alpha, diversifying the mechanism and reducing correlation with standard style anchors.
3. **Replace static blending coefficients with volatility-scaled weights.** — Volatility-scaling ensures the signal is not dominated by high-vol components during regimes where they underperform, improving the consistency of performance (Martin ratio).

