# Factor `1442e7e7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d1e10707`; explore=`57dfbefd`; inspirations=`7d7e9a87`, `59ea35d9`

## Why this mutation
I am replacing the redundant price-momentum mechanism with a structural price-volume interplay signal, specifically using the Amihud-like illiquidity proxy and relative volume to capture market microstructure. By Z-scoring the cross-sectional output and applying a binary regime filter on the USDRUB trend, I reduce style correlation and improve trend consistency.

## Insights used
- strategy_mutation
- policy_bias
- mechanism_reinitialization

## Concrete changes from the parent
1. **Replaced raw momentum with a liquidity-conditioned signal: price position (c-l)/(h-l+eps) * relative_volume.** — Moving from price-only momentum to volume-conditioned intra-day price position reduces style correlation with existing momentum factors and captures microstructure-driven liquidity pressure.
2. **Integrated binary macro-regime filtering using a 20-day USDRUB trend sign.** — Replacing noisy linear trend multipliers with a binary indicator filter ensures the factor only expresses itself during clear FX-regimes, reducing drawdown and improving the Martin ratio.
3. **Applied cross-sectional ZSCORE to the final factor output.** — Normalizing the factor cross-sectionally via ZSCORE ensures neutrality and reduces the impact of extreme outliers in individual stock signals.

