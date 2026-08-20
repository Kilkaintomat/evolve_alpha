# Factor `05455850` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9dd4cdee`; explore=`7e87178e`; inspirations=`154f88b9`, `a4016a68`

## Why this mutation
I am introducing a macro-regime interaction by incorporating USDRUB into the microstructure flow, while simultaneously tightening the signal decay to 25 days to address excessive autocorrelation. This combination targets the identified high turnover and poor tail performance by making the signal both more responsive to market stress and more context-aware.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.962) and signal_turnover_ann (44.1) suggest the signal is too slow. Reduce the 60-day DECAYLINEAR to 20-30 days to improve responsiveness and capture faster market regime shifts.
- [policy_bias_optimization][fragile][high]: Negative martin_recency (-3.914) indicates poor performance consistency across time blocks. Introduce a sign-consistency check using TS_SKEW or TS_MEAN of the signal to filter out noisy regime-dependent returns.
- [matrix_reinitialization][beneficial][high]: The current signal uses simple gap + flow_pressure. Incorporate exogenous context like USDRUB or Brent, which are available, to capture macro-regime interaction effects not present in the current pricing-only model.

## Concrete changes from the parent
1. **Reduced signal decay from 60 to 25 days and incorporated USDRUB returns.** — Shortening the decay increases sensitivity to recent market microstructure changes, while USDRUB correlation helps calibrate the signal against macro-regime shifts, reducing reliance on pure historical pricing.
2. **Added a sign-consistency filter using a short-term rolling mean of the signal.** — By filtering out low-conviction signals (where the recent mean trend is near zero), we improve tail performance and martin_recency by avoiding choppy, regime-uncertain trading periods.

