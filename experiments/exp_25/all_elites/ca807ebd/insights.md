# Factor `ca807ebd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8244097e`; explore=`c566ba00`; inspirations=`c1e6987e`, `180d647e`

## Why this mutation
The prior models suffered from excessive turnover, low signal persistence, and negative IC. By introducing a longer-term trend-following component (60-day momentum) combined with a regime-sensitive macro-tilt (USDRUB correlation), this model targets persistent anomalies while actively dampening high-frequency noise through robust multi-decay smoothing.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][beneficial][medium]
- [information_horizon][fragile][high]

## Concrete changes from the parent
1. **Implemented a dual-horizon smoothing mechanism using DECAYLINEAR(..., 120) to enforce persistence and reduce signal churn.** — High turnover penalized the fitness of previous iterations. By forcing a 120-day decay, the signal becomes more structurally stable and aligns with long-term persistent anomalies rather than ephemeral microstructure noise.
2. **Added a macro-regime interaction term by correlating stock returns with USDRUB moves over 60 days.** — The inclusion of exogenous context (USDRUB) provides a structural alpha source that is less prone to the noise of purely price-volume indicators. It introduces regime-conditional behavior, which helps the factor survive different market phases.

