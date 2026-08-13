# Factor `3b9dce41` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`742f8149`; explore=`1322845a`; inspirations=`6d9182ad`, `25ed0dec`

## Why this mutation
I am introducing a macro-factor shift using BRENT oil prices alongside USDRUB to diversify the macro-alpha source, while simultaneously improving signal stability by replacing the arbitrary 0.6/0.4 weighting with an adaptive rank-based blend. These changes aim to improve the low RankIC and restore the lost fitness observed in recent lineage regressions.

## Insights used
- strategy_mutation: High signal_turnover_ann (101.7) penalizes fitness unnecessarily.
- policy_bias_optimization: The 0.6/0.4 weighting of trend_signal and gap_signal is arbitrary.
- strategy_mutation: Introduce a macro-factor shift based on BRENT oil prices alongside USDRUB

## Concrete changes from the parent
1. **Integrated BRENT and USDRUB macro-trends as a regime-aware signal multiplier; specifically, applied a sign-based flip to the trend signal derived from 60-day price changes of both assets.** — Diversifying the macro-tilt beyond only USDRUB better captures the commodity-linked beta of the MOEX index, providing a more robust source of alpha that is less prone to FX-only regime shocks.
2. **Replaced arbitrary static weights with a rank-based adaptive blending mechanism; specifically, combined trend and gap components using RANK(trend_signal) + RANK(gap_signal) for equal-footing cross-sectional integration.** — Static weights are fragile; rank-based blending ensures both signals contribute meaningfully to the cross-section regardless of their absolute scalar magnitudes, improving signal stability and reducing sensitivity to outliers.
3. **Lengthened EMA windows and transitioned to DECAYLINEAR for gap signals; specifically increased window from 60 to 120 days.** — Lengthening windows smooths out high-frequency noise, which directly reduces signal_turnover_ann and improves the factor_autocorr_raw towards the 0.9 target for lower regularizer penalties.

