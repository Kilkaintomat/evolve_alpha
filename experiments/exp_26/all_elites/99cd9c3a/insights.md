# Factor `99cd9c3a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`4d372a50`; explore=`08fe2606`; inspirations=`c8c6f878`, `2f316d76`

## Why this mutation
I am combining the microstructure-liquidity coupling mechanism from the parent with a new regime-adaptive volatility filter. By using a realized-volatility-to-Parkinson ratio as a regime filter, I improve signal robustness in volatile regimes, which directly addresses the low Martin ratio observed in the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [policy_bias][fragile][medium]

## Concrete changes from the parent
1. **Introduced a volatility-regime filter using the ratio of Parkinson range to realized volatility.** — Simple volatility dampening often fails in regime transitions; by comparing the range-based volatility to standard realized volatility, the factor can identify 'noisy' regimes where signal conviction should be lowered. This helps normalize the factor across different market phases, improving the Martin ratio.
2. **Replaced the linear USDRUB multiplier with an EMA-smoothed trend-sign multiplier.** — Macro-regime indicators are prone to noise; smoothing the FX trend and converting it into a sign-based regime filter improves the stability of the macro-multiplier and prevents it from disproportionately scaling the signal during minor fluctuations.

