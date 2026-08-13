# Factor `b688fcd2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4fa38f87`; explore=`9752f129`; inspirations=`1c9447fc`, `f7855849`

## Why this mutation
This mutation preserves the multi-factor structure (PV-correlation, FX-regime, Vol-damp) while addressing the identified turnover and ICIR weaknesses. By increasing the EMA span and recalibrating the volatility dampener to be risk-aware, we aim to reduce churn and improve signal consistency, adhering to the insights on turnover optimization and parameter tuning.

## Insights used
- turnover_optimization
- mechanism_mutation
- parameter_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Increased EMA temporal smoothing span from 10 to 20 bars to reduce signal churn.** — High signal turnover leads to excessive execution costs; increasing the smoothing span helps stabilize the signal, improving the trade-off between information decay and transaction costs.
2. **Recalibrated FX trend component window from 60 to 20 days and integrated Parkinson volatility into a risk-parity weight modifier.** — Shorter windows for macro components improve responsiveness to faster regime shifts, while Parkinson-based risk adjustments provide better control over position sizing in volatile regimes.

