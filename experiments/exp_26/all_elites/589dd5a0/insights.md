# Factor `589dd5a0` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9dd86ecb`; explore=`ea584780`; inspirations=`97245536`, `b5d32696`

## Why this mutation
I am synthesizing the macro-regime filtering from Parent 1 with the refined microstructure mean-reversion of Parent 2, while adding a robust signal-smoothing EMA(20) to address the high turnover penalty identified in the lineage. By replacing the brittle additive macro_tilt with a multiplicative dampener and adding a volatility-range scaling factor, the signal becomes more robust to market noise while remaining sensitive to liquidity-driven reversals.

## Insights used
- [strategy_mutation][harmful][high]: The signal_turnover_ann (114.6) is excessively high, resulting in heavy turnover_reg (0.287) penalties. Increase smoothing (higher EMA period) or incorporate rank-based persistence to reduce churn.
- [mechanism_expansion][beneficial][high]: The microstructure pressure (overnight_gap - micro_reversion) is a strong signal. Explore adding a volatility-range metric (e.g., Parkinson range) to dynamically scale the intensity of this mean-reversion factor.
- [parameter_tuning][beneficial][medium]: The factor combines liquidity_gate and v_gate multiplicatively, which compresses the factor's cross-sectional spread. Test additive combinations or clipping/capping these gates to maintain signal amplitude.

## Concrete changes from the parent
1. **Increased signal smoothing from EMA(3) to EMA(20) and replaced the high-churn additive structure with a more robust multiplicative gating mechanism.** — High turnover was identified as a primary drag on net fitness; increasing the smoothing period directly addresses the churn penalty while preserving the underlying signal logic. Moving from additive to multiplicative gating prevents signal compression and allows the volatility gate to act as a proper regime-filter.
2. **Introduced a Parkinson-range based dynamic scaling factor to modulate the intensity of the microstructure mean-reversion component.** — Scaling by volatility range ensures the mean-reversion signal has higher conviction when it occurs in regime-appropriate (lower) volatility, improving the risk-adjusted return of the strategy.

