# Factor `2ee45aef` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6d8cf445`; explore=`edc3ca2d`; inspirations=`6e4b446a`, `d5ba88f5`

## Why this mutation
This mutation pivots from a high-churn price-range oscillator to a macro-conditioned microstructure model, incorporating a USDRUB-trend interaction to improve structural persistence and reduce style crowding. By replacing nested SMA smoothing with DECAYLINEAR and adding a macro-regime modulator, we aim to lower signal turnover while diversifying away from saturated momentum signals.

## Insights used
- [mechanism_redefinition][harmful][high]
- [turnover_optimization][harmful][high]
- [mechanism_innovation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the high-churn KDJ/Stochastic oscillator with a macro-conditional microstructure signal using USDRUB trend interactions.** — The original oscillator was a saturated momentum clone with excessive turnover; incorporating a macro-regime signal (USDRUB) provides a structural anchor that is less correlated with pure price-based momentum.
2. **Applied DECAYLINEAR smoothing for signal stability and switched from nested SMA to a single, longer lookback window.** — Nested averages were inducing lag and noise; consistent recency-weighted decay reduces the turnover penalty and improves rank stability by favoring more recent information.

