# Factor `42ed2420` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8eeb46bf`; explore=`94320a40`; inspirations=`d1e3ce01`, `0550a97c`

## Why this mutation
I am introducing a liquidity-shock mechanism based on turnover-to-volume ratio variance to replace redundant volatility components, and simultaneously sharpening the signal responsiveness by shortening the SMA windows to improve the IC decay horizon.

## Insights used
- [strategy_mutation][beneficial][high]
- [matrix_reinitialization][beneficial][high]
- [parameter_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Replaced static volatility scaling with a dynamic liquidity-shock measure (turnover deviation) to capture microstructure anomalies.** — Parent 2's volatility gate was static; replacing it with a liquidity-shock measure (relative turnover deviation) allows the factor to prioritize high-conviction, liquid regimes which historically improves Martin Recency.
2. **Reduced EMA and rolling window lengths (40 to 20) to improve signal responsiveness and IC decay.** — The current signal is too smooth (high autocorrelation); shorter windows allow the factor to capture ephemeral overnight momentum and microstructure frictions before they decay.

