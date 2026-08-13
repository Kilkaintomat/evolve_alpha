# Factor `7cb32c98` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`286ad8c7`; explore=`d934d2dc`; inspirations=`f5cc5e9f`, `fd1379de`

## Why this mutation
I am introducing a cross-sectional liquidity-weighted momentum mechanism and replacing the rigid Parkinson denominator with an intraday gap measure to improve predictive power and reduce style correlation. The changes aim to address the identified weaknesses in turnover, signal persistence, and macro-regime sensitivity while preserving the proven residual momentum backbone.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce an overnight gap measure (Open/Close ratio).
- [strategy_mutation][beneficial][medium]: The 126-day DECAYLINEAR momentum component is too long for the current 40-bar IC decay horizon. Align momentum decay windows closer to the actual information decay horizon of 40 bars.
- [strategy_mutation][harmful][high]: The VWAP signal (vwap_div * RANK(val)) is negative-weighted, assuming mean reversion.

## Concrete changes from the parent
1. **Integrated an overnight gap component (Open/Close price ratio) into the alpha signal.** — Overnight gaps capture information diffusion patterns distinct from intraday VWAP pressure; integrating this diversifies the signal against standard momentum crowding.
2. **Reduced the momentum DECAYLINEAR window from 126 to 40 bars to align with the observed information decay horizon.** — Shortening the window improves responsiveness to the 40-bar information decay horizon, effectively increasing RankIC and reducing the impact of outdated momentum trends.
3. **Replaced the negative-weighted VWAP mean-reversion signal with an additive liquidity-weighted momentum mechanism.** — Negative VWAP weighting was capturing noise; replacing it with liquidity-weighted momentum leverages volume as a confirmation tool for trend intensity.

