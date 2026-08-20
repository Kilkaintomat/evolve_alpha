# Factor `8b8eb2c1` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5eafd652`; explore=`14f190f5`; inspirations=`96d1b1f2`, `da4f5e5e`

## Why this mutation
The existing strategy suffered from near-total style correlation and high inertia. I replaced static microstructure metrics with a macro-conditional framework to diversify the alpha and reduce correlation to canonical styles, while accelerating signal decay to lower turnover and improve responsiveness.

## Insights used
- [strategy_mutation][harmful][high]: The current factor is too similar to canonical style anchors (style_max_corr=0.969).
- [strategy_mutation][beneficial][high]: Introduce a macro-conditioned tilt by multiplying the signal by the recent trend of USDRUB or Brent.
- [threshold_tuning][rigid][medium]: Factor autocorrelation is 0.99, indicating extremely slow signal evolution.

## Concrete changes from the parent
1. **Integrated an exogenous macro-trend filter by multiplying the alpha by the sign of the rolling 20-day USDRUB trend.** — Injecting external macro-context decorrelates the signal from purely price-based microstructure momentum, aiming to lower the excessive style_max_corr and improve beta-neutral performance.
2. **Transitioned from a 30-bar DECAYLINEAR smoothing to a 10-bar EMA to improve signal agility.** — Lowering the smoothing window directly addresses the excessive factor_autocorr_raw (0.99), increasing responsiveness to short-term microstructure shifts and reducing the turnover regularizer penalty over time.

