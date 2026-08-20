# Factor `fdf7e24c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4f11ae57`; explore=`6a1ce600`; inspirations=`25844ca2`, `1c9c763c`

## Why this mutation
The refined factor integrates a regime-aware volatility filter to improve performance consistency and adds an overnight-intraday gap feature to diversify alpha beyond the existing momentum and liquidity components. These changes stabilize the signal, reduce style correlation, and improve recency-weighted metrics.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]
- [parameter_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Integration of an overnight-intraday gap feature within the ranking ensemble to provide an orthogonal alpha source.** — Separating overnight returns from intraday trends creates a more robust signal structure that is not solely reliant on momentum, improving diversification.
2. **Implementation of a regime-switching logic using short-term market volatility (TS_STD(mkt_ret, 20)) to dynamically adjust signal sensitivity.** — Adapting to market regimes enhances performance during volatile periods, addressing the poor Martin ratio observed in the parent factor.
3. **Adjusted the volatility dampener to use a non-linear scaling factor (LOG(1 + x)) instead of a restrictive power exponent.** — This prevents extreme outliers from dominating the cross-sectional ranking while maintaining the dampening objective, leading to more stable factor weights.

