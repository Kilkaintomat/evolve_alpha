# Factor `c566ba00` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f7a1ba87`; explore=`a666c137`; inspirations=`975c4f25`, `82ac6847`

## Why this mutation
The current factor suffers from high turnover and short information horizons, evidenced by high signal turnover and decay windows. I am replacing the existing fragile reversal component with a robust distance-to-high measure and extending decay horizons to stabilize the ranking and satisfy the turnover regularizer constraint.

## Insights used
- The signal information horizon (ic_decay_horizon_raw=1.0) is too short, leading to high turnover (126.4). Increase DECAYLINEAR windows from 20/60 to 120+ to improve stability.
- Negative Rank IC (-0.0105) indicates the current gap-minus-pressure mechanism is inverted. Flip the sign of the raw_factor to align with residual returns.
- Explore 'path quality' by including distance to the 60-day rolling high (close / TS_MAX(high, 60)) to capture momentum decay or trend exhaustion signatures not currently represented.

## Concrete changes from the parent
1. **Implemented a distance-to-rolling-high component (close / TS_MAX(high, 60)) to capture momentum decay patterns.** — Adding a trend exhaustion signal provides a structural, behavioral component that is less style-correlated than raw returns or microstructure pressure, helping with style_max_corr.
2. **Increased DECAYLINEAR windows to 120 days for all components.** — Extending the decay horizon directly addresses the high turnover regularizer penalty and improves rank autocorrelation, which was identified as a critical bottleneck for fitness.
3. **Inverted the entire raw alpha expression sign.** — Directly addresses the negative Rank IC observed in historical performance, ensuring the final ranking aligns with forward residual returns.

