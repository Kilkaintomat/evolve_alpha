# Factor `683f5da0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`892fab0c`; explore=`ff05fe68`; inspirations=`31e8b761`, `0527f453`

## Why this mutation
Addressed excessive signal turnover by introducing a decay-based smoothing mechanism (DECAYLINEAR) and stabilized the microstructure pressure signal with normalization to ensure balanced contribution from reversal and pressure components. This strategy preserves the unique signal mechanism while mitigating the high turnover penalty observed in the lineage.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (276) significantly penalizes fitness via turnover_reg (0.69). Strategy currently lacks sufficient smoothing. Apply DECAYLINEAR or EMA to the final factor to reduce churn and improve net PnL.
- [parameter_optimization][rigid][medium]: The factor uses a hardcoded 0.5 multiplier for the reversal component. This arbitrary weighting ignores cross-sectional variance. Use ZSCORE on individual components before summation to ensure balanced contribution from pressure and reversal.

## Concrete changes from the parent
1. **Integrated DECAYLINEAR smoothing for signal persistence; explicitly replaced raw mean-based smoothing with a decay-based operator.** — High churn rates (lineage: 276.1) were cannibalizing fitness. DECAYLINEAR prioritizes recent data points to retain sensitivity while dampening high-frequency noise, which helps reduce turnover regularizers.
2. **Replaced hardcoded coefficients with ZSCORE normalization per component before aggregation.** — Hardcoded weights (0.5) are sensitive to cross-sectional distribution shifts. Z-scoring components ensures both reversal and pressure mechanisms have equal weight regardless of absolute scale, improving robustness across different market regimes.

