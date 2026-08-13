# Factor `1f494918` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c448e4fc`; explore=`cb7fde20`; inspirations=`8cd9bb86`, `ccdaa1c7`

## Why this mutation
I am replacing the global macro-multiplier logic (which showed low RankIC) with a localized microstructure-based reversal mechanism. By incorporating Amihud-adjusted short-term reversal (1-5 days), I aim to capture idiosyncratic microstructure frictions rather than noisy macro trends, improving the signal's information horizon.

## Insights used
- [mechanism_design][beneficial][high]: Introduce a liquidity-conditioned reversal mechanism. Replace the weak momentum term with a short-term (1-5 day) return reversal adjusted by the Amihud illiquidity proxy to capture microstructure frictions.
- [strategy_mutation][harmful][high]: The current signal uses fx_trend as a multiplier, which flips the entire cross-section based on macro drift.
- [parameter_tuning][fragile][medium]: The decay window (60) is too long for the observed RankIC decay (2.5 bars).

## Concrete changes from the parent
1. **Replaced global FX-macro trend multiplier with a localized Amihud-adjusted short-term reversal signal.** — The global trend multiplier introduced noise that overwhelmed individual asset performance. Shifting to an idiosyncratic liquidity-adjusted reversal focuses on microstructure mispricing, which is more robust for cross-sectional ranking.
2. **Shortened the signal decay and smoothing from 60 days to 10 days.** — The previous 60-day window was too sluggish for the observed 2.5-bar information decay, leading to stale signals. Shortening the window improves RankICIR by better capturing short-term alpha.

