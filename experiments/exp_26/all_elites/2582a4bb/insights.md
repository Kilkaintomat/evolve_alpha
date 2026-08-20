# Factor `2582a4bb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a0fe1db4`; explore=`6cd84bd7`; inspirations=`0e39c4f6`, `c3dd2a89`

## Why this mutation
The current generation exhibits high turnover-related cost drag from an over-sensitive microstructure model. By incorporating a macro-regime filter based on USDRUB trends and extending the signal smoothing windows, I satisfy the need for lower rank autocorrelation while preserving the successful intraday-gap alpha generation.

## Insights used
- strategy_mutation[beneficial][high]
- policy_bias[beneficial][high]
- strategy_mutation[beneficial][medium]

## Concrete changes from the parent
1. **Increased signal smoothing from 30 to 90 days for the gap-conviction component.** — High annual turnover (261.1) is severely penalizing net fitness. Increasing the EMA window forces the signal to capture persistent regime-level trends rather than transient noise, reducing churn and improving the net PnL after turnover costs.
2. **Introduced a USDRUB-trend macro filter to modulate alpha intensity.** — Negative martin_recency suggests the factor struggles across non-stationary market regimes. A tanh-scaled USDRUB trend filter allows the mechanism to dampen exposure during high-volatility FX regimes, improving signal consistency.
3. **Replaced short-term volatility scaling with a 60-day window.** — Short-term volatility spikes (20-day) often lead to erratic signal scaling. A 60-day window provides a more robust risk measure that prioritizes stable alpha over transient volatility-driven rebalancing.

