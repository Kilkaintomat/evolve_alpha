# Factor `513bb5ac` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`327c0a0e`; explore=`ba7499e5`; inspirations=`0ce3c517`, `591f0eb9`

## Why this mutation
The existing factor suffers from excessive churn and relies on poorly calibrated ensemble weights. I am introducing a dynamic weighting scheme based on volatility and signal quality, while extending the lookback windows to maximize signal persistence and reduce regularizer drag.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced fixed ensemble weights with dynamic volatility-adjusted scales; specifically introduced a Parkinson-range vol ratio to modulate component signals.** — Fixed weights lead to regime-inappropriate exposure; scaling components by their individual volatility-dampeners ensures higher conviction components dominate during stable periods.
2. **Expanded lookback windows for micro-structure and momentum components (60d to 120d); specifically updated CS_spread and momentum trend windows.** — Standard 20d windows are too sensitive to microstructure noise; longer windows improve rank-autocorrelation and yield more stable, tradable alpha.
3. **Implemented asymmetric overnight gap weighting; specifically applied a bias to prioritize negative (panic) gaps over positive ones.** — Panic sell-offs (negative gaps) exhibit stronger mean-reversion characteristics than positive gaps, providing a more robust signal for reversals.

