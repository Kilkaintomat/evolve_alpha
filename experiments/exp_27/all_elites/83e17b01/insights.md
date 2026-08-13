# Factor `83e17b01` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7a12a7b6`; explore=`a5e18336`; inspirations=`2f18fde5`, `b56c414b`

## Why this mutation
Increased the responsiveness of the flow signal to reduce sluggishness and signal-turnover issues identified in the lineage. By introducing a cross-sectional interaction between VWAP pressure and signed flow, the factor captures regime-dependent microstructure dynamics more effectively than a linear combination.

## Insights used
- [strategy_mutation] (harmful) (high): The factor has excessive autocorrelation (0.995) and slow IC decay (15.5).
- [strategy_mutation] (beneficial) (high): Integrate a trend-quality measure like 'price range volatility' (High-Low/Close) to condition the flow signal.
- [strategy_mutation] (beneficial) (high): Introduce a cross-sectional product or non-linear interaction (e.g., pressure * sign(flow)) to capture regime-dependent price dynamics.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 40 to 20 bars to increase signal agility.** — High autocorrelation and slow IC decay indicate the factor is too sluggish. Shortening the decay window forces the model to respond more quickly to evolving price-volume dynamics, directly addressing the turnover and IC decay constraints.
2. **Replaced linear summation with an interaction term: factor = (Flow * SIGN(Pressure)) * Volatility_Adjustment.** — Linear combinations often wash out regime-specific signals. By conditioning the flow direction on the sign of the VWAP pressure, we create a more selective mechanism that filters for momentum consistent with intraday microstructure pressure, improving signal quality.

