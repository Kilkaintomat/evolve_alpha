# Factor `f1093ed1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4f08f7e3`; explore=`091440ba`; inspirations=`121487b7`, `28430cd5`

## Why this mutation
Increased the DECAYLINEAR smoothing window to combat high signal turnover and adapted the intraday component to include a more robust Overnight Gap measure. These changes directly address the identified turnover penalty and information horizon decay while preserving the beta-neutral signal structure.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (205.1). The DECAYLINEAR(60) smoothing is insufficient to curb churn. Mutate by increasing the DECAYLINEAR window or introducing a target rank-autocorrelation constraint via WMA_CN.
- [new_mechanism][beneficial][high]: Incorporate intraday gap behavior (open - prev_close). Current microstructure signal only uses (c/o)-1.0. Adding overnight return dynamics can improve the information horizon (currently 18.2 bars).
- [strategy_mutation][fragile][medium]: Parkinson volatility scaling (final_signal / vol) is volatile itself. Apply EMA smoothing to the volatility component to reduce factor churn and stabilize the ranking across market regimes.

## Concrete changes from the parent
1. **Increased signal smoothing window and applied EMA to the volatility denominator to stabilize ranking turnover.** — High turnover metrics indicated the previous smoothing window was insufficient; smoothing the volatile Parkinson volatility component prevents signal spikes during periods of high price ranges, reducing unnecessary rebalancing.
2. **Incorporated an overnight gap component (open/close_lag) into the microstructure alpha signal.** — Overnight information is distinct from intraday microstructure pressure; adding this component captures gap-based risk premia, lengthening the information horizon and improving signal robustness.

