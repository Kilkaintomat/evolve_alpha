# Factor `8061bc4a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cd4c1b68`; explore=`836764eb`; inspirations=`7c38b3b4`, `65137898`

## Why this mutation
I have stabilized the factor by significantly increasing the lookback windows to prioritize low-churn structural signals, while replacing the noisy linear regime scaling with a more robust threshold-gating mechanism. These changes address the harmful high-turnover patterns reported in the lineage while preserving the core beta-mispricing mechanism.

## Insights used
- turnover_optimization
- mechanism_tuning
- risk_management

## Concrete changes from the parent
1. **Increased signal persistence by extending rolling windows from 120/500 to 252/500 and replacing short-term sensitivity with longer-term structural estimates.** — High turnover (102.2) and low autocorrelation (0.786) were identified as major fitness detractors; stabilizing the input components directly addresses the turnover penalty.
2. **Replaced linear market-volatility scaling with a non-linear threshold-based regime filter using indicator functions.** — Linear scaling was identified as overly sensitive to moderate noise; a threshold-based approach prevents the system from over-trading during steady-state market conditions while maintaining responsiveness to shock regimes.

