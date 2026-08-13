# Factor `3abe0cd2` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`79743b89`; explore=`9f98c5bd`; inspirations=`716cb3e1`, `77066b6e`

## Why this mutation
The current signal suffers from high turnover and poor Martin recency, largely due to an aggressive micro-reversion component and insufficient dampening in volatile regimes. By increasing the EMA smoothing windows and refining the volatility gate, we aim to stabilize the signal, reduce execution costs, and improve the consistency of the beta-neutral book.

## Insights used
- Factor turnover is high (signal_turnover_ann: 213.9, autocorr: 0.417). The mechanism lacks long-term structural persistence. Mutation should increase the EMA smoothing of the final raw_signal to improve rank stability and reduce turnover costs.
- Martin recency (-2.417) is poor, indicating inconsistent returns or significant drawdowns. The Parkinson-based vol_gate might be too aggressive during market regimes, causing churn. Suggest replacing the square in vol_gate with a less aggressive exponent.
- The overnight_gap component is currently a small additive factor (0.2). Given the market structure, it might contain independent signal alpha. Test scaling the overnight_gap weight or using a longer-term memory (EMA) for it.

## Concrete changes from the parent
1. **Increased EMA smoothing windows for trend and overnight components; specifically trend EMA updated from 80 to 120, and gap signal smoothed with EMA(40).** — Longer smoothing windows reduce signal noise and rank churn, which directly addresses the high signal_turnover_ann and improves rank stability for the beta-neutral book.
2. **Refined Parkinson volatility gate dampener; changed the power from 2.0 to 1.5.** — A less aggressive power curve prevents the vol_gate from extreme suppression during moderate volatility periods, which helps preserve signal coverage and improves the consistency of the Martin recency.
3. **Adjusted weights in signal synthesis: reduced micro_reversion impact and increased overnight gap scaling.** — Reducing the weight of the short-term reversion component (which decays rapidly) mitigates excessive churn, while higher overnight gap weighting captures persistent structural drift.

