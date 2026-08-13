# Factor `6c99b1f0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f6b662a2`; explore=`bc28df45`; inspirations=`e40fdb86`, `0c297c49`

## Why this mutation
This mutation preserves the microstructure mechanism of Parent 2 while addressing the 'performance bottleneck' and 'turnover_optimization' insights by replacing the static EMA with a dynamic adaptive decay mechanism and normalizing inputs to improve RankIC robustness. Integrating an overnight return component further diversifies the signal against pure intraday microstructure noise.

## Insights used
- performance_bottleneck
- turnover_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Replaced the static 60-day EMA with a volatility-weighted adaptive decay mechanism.** — Static EMA windows often over-dampen alpha during regime shifts. By using a decay factor scaled by inverse Parkinson volatility, the signal becomes more responsive in low-volatility regimes where alpha is cleaner.
2. **Integrated an overnight return gap component (Close_prev to Open) as a cross-sectional signal.** — Overnight gaps capture behavioral and news-driven information distinct from intraday VWAP pressure, improving signal diversification and reducing reliance on the intraday-only microstructure model.
3. **Normalized all microstructure components using ZSCORE before additive combination.** — Unbalanced component scales (e.g., exec pressure vs impact bias) lead to one signal dominating the ranking. Z-scoring ensures each component contributes equally to the final cross-sectional rank.

