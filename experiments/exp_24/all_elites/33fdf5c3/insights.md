# Factor `33fdf5c3` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`0d6ac053`; explore=`3e9ffc0c`; inspirations=`bf364aff`, `ff89b096`

## Why this mutation
The mutation focuses on stabilizing the high-turnover mechanism of the selected parent by increasing the decay windows and replacing rapid regime-flipping logic with more robust, rank-based normalization. By shifting from Tanh-based macro-masking to a smoother scaling, and reducing the sensitivity to market noise, we expect to lower annual turnover and improve the risk-adjusted performance.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (51.5) compared to target (<10). The DECAYLINEAR(120/30) and regime_mask multiplication cause rapid signal flipping. Increase DECAYLINEAR windows to 200/60 for stability.
- [policy_bias][fragile][medium]: The regime_mask uses Tanh on EMA differences, potentially saturating to +/-1.0 and causing abrupt sign flips in the cross-section. Use a more gradual scaling function or smaller coefficient.
- [strategy_mutation][beneficial][medium]: Raw alpha construction blends multiple signals with ZSCORE normalization (vol_of_vol). The interaction with RANK() on the final signal likely dilutes the individual component strengths. Test additive RANKing.

## Concrete changes from the parent
1. **Increased signal decay windows to reduce turnover; specifically changed DECAYLINEAR windows from 120/30 to 200/60.** — High turnover was identified as the primary detractor from fitness; longer memory horizons naturally act as a low-pass filter on signal noise, reducing unnecessary trades.
2. **Replaced saturating Tanh regime-mask with a linear, non-saturating coefficient scaling.** — Abrupt sign flips caused by Tanh saturation were leading to inconsistent performance; linear scaling ensures the signal intensity remains proportional to the macro context without creating extreme, ungrounded reversals.
3. **Switched from a single RANK() at the end to an additive rank-blending approach.** — Blending signals by ranking individual components before summing preserves the unique information contained in each signal, preventing ZSCORE-based normalization from overwhelming weaker, high-quality idiosyncratic factors.

