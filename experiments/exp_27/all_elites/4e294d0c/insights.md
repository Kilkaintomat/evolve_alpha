# Factor `4e294d0c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`02265e65`; explore=`ed435038`; inspirations=`188b8969`, `fe81bbda`

## Why this mutation
The current alpha signal is penalized by high turnover and suboptimal scaling. I am introducing a macro-regime filter using USDRUB changes to modulate institutional flow conviction and replacing the slow TS_STD volatility scalar with a faster, more adaptive window to reduce noise during spikes.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [volatility_scaling][rigid][medium]

## Concrete changes from the parent
1. **Integrated an adaptive USDRUB-based macro-regime filter for flow signals.** — By multiplying the flow conviction by the sign of the USDRUB 20-bar trend, the model shifts exposure based on FX volatility, improving signal differentiation in liquid, macro-sensitive names.
2. **Replaced static 60-bar TS_STD normalization with a more responsive 30-bar rolling volatility scalar.** — Switching to a faster volatility scalar allows for earlier signal suppression during market shocks, which protects the beta-neutral book from tail-risk blowouts.
3. **Replaced SIGNEDPOWER(..., 2) with a power of 1.5 to dampen noise amplification.** — High power functions over-amplify noise in low-conviction regimes; reducing the power maintains tail separation while increasing signal robustness.

