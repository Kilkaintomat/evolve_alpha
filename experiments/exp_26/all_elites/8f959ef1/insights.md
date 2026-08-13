# Factor `8f959ef1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bee5edcc`; explore=`76e1a172`; inspirations=`45637f83`, `41b2adb7`

## Why this mutation
This mutation preserves the high-performing volume-weighted momentum and volatility-gating mechanisms of the parent while introducing a multi-horizon overnight gap component to capture intraday vs overnight return premiums. By scaling the microstructure reversal (Close/VWAP) by turnover and shifting the macro-filter to a directional USDRUB trend instead of absolute volatility, the mechanism becomes adaptive to currency-equity regimes while reducing churn via longer-term smoothing.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Introduced a multi-horizon overnight gap and intraday trend decomposition.** — Decomposing returns into overnight and intraday components allows the factor to exploit distinct microstructure behaviors, addressing the missed overnight premium in MOEX data.
2. **Shifted macro-regime dampening from absolute volatility to directional USDRUB trend.** — Using the directional trend allows the signal to flip or scale based on currency-equity correlation regimes, providing more granular adaptation than a simple inverse-volatility gate.
3. **Extended smoothing windows and added cross-sectional liquid-volume capping to reversal components.** — Increasing EMA windows reduces signal churn (turnover), while capping reversal signals by liquidity (volume) ensures mean-reversion alpha is only captured where it is tradable.

