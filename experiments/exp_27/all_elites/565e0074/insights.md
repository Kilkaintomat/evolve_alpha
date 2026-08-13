# Factor `565e0074` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`73d7e15d`; explore=`6b77a646`; inspirations=`2e6f93a0`, `c7d3116c`

## Why this mutation
I am introducing a liquidity-volatility interaction feature to replace the noisy FX macro-gate, as suggested by the insights, while simultaneously reducing the DECAYLINEAR window from 90 to 60 days to improve responsiveness. These changes aim to lower style correlation with momentum while maintaining the low turnover required for the beta-neutral fitness.

## Insights used
- The current macro-gate (FX correlation) is too noisy, harming the Martin ratio. Replace FX-based logic with a liquidity-volatility interaction feature to better isolate regime tails.
- The 90-bar DECAYLINEAR smoothing creates extreme rank autocorrelation (0.998). Reduce this window to 40-60 to improve responsiveness while keeping turnover within bounds.
- The factor currently relies on price-based momentum, leading to a style_max_corr of 0.744. Incorporate dividend yield or accounting fundamental data to lower style correlation.

## Concrete changes from the parent
1. **Replaced the FX-based macro gate with a liquidity-volatility interaction feature; specifically used (RANK(volume) / (parkinson_vol + 1e-9)).** — The FX-correlation gate was identified as a source of noise; substituting it with a structural liquidity-volatility metric helps isolate regime tails based on market microstructure rather than exogenous macro risks.
2. **Reduced the DECAYLINEAR smoothing window from 90 bars to 60 bars.** — This adjustment improves the signal's responsiveness and corrects the near-extreme rank autocorrelation while remaining within the bounds required to keep turnover costs low.

