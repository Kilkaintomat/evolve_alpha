# Factor `f70cf148` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`6e4b446a`; explore=`edc3ca2d`; inspirations=`6d8cf445`, `08c06cd6`

## Why this mutation
Replaced the fragile KDJ-style oscillator with a macro-conditional, volume-weighted alpha signal. By incorporating USDRUB trend interaction and VWAP-based price pressure, the new mechanism shifts focus from noise-heavy reversal to liquid, regime-aware alpha.

## Insights used
- mechanism_redefinition
- turnover_optimization
- mechanism_innovation

## Concrete changes from the parent
1. **Replaced short-window price oscillators with a macro-modulated, volume-weighted price pressure signal.** — Moving away from high-churn momentum/reversal clones reduces turnover and improves IC stability. Integrating exogenous macro trends (USDRUB) provides style independence and regime awareness.
2. **Utilized DECAYLINEAR for signal persistence instead of nested SMA smoothing.** — Nested averages produce excessive lag and phase shifting; decay-based operators provide superior recency-weighting, which is crucial for capturing short-term alpha signals.

