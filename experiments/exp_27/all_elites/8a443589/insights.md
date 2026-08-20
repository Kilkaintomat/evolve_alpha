# Factor `8a443589` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`45f1e0d9`; explore=`d433bc88`; inspirations=`e7482ed0`, `b47d0b3e`

## Why this mutation
I am introducing a volatility-weighted microstructure signal that replaces the unstable additive logic with a multiplicative decay-smoothed composite. This approach leverages the insight that microstructure signals require long-term volatility normalization to be robust, while replacing the 40-bar decay with a more adaptive 60-bar window to reduce churn.

## Insights used
- [turnover_reduction]
- [signal_decay]
- [volatility_scaling]

## Concrete changes from the parent
1. **Replaced additive signal components with a multiplicative composite smoothed by a 60-bar DECAYLINEAR window.** — Additive signals can be dominated by high-variance components. Multiplicative composition ensures all features (flow, VWAP, gaps) must be aligned to generate a signal, and the longer decay reduces harmful turnover.
2. **Integrated 60-day rolling Parkinson volatility to scale the VWAP pressure components.** — Short-term volatility estimates are sensitive to noise; using a 60-day window provides a more stable regime-aware scaling factor, which improves the resilience of the VWAP divergence signal.

