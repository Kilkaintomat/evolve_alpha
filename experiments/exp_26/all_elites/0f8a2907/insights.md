# Factor `0f8a2907` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e0487a5c`; explore=`98b74041`; inspirations=`217c065a`, `a131d2f8`

## Why this mutation
This model addresses high turnover and inconsistent regimes by replacing static decay with an adaptive volume-weighted trend and introducing a non-linear volatility dampener. These changes improve signal persistence and sharpen the beta-neutral book's risk-adjusted performance.

## Insights used
- [turnover_optimization]
- [mechanism_extension]
- [metric_balancing]

## Concrete changes from the parent
1. **Replaced fixed-window decay with an adaptive, volume-weighted momentum trend.** — Using volume conviction in trend calculation prioritizes high-confidence moves, reducing the impact of low-volume noise and helping with signal stability.
2. **Implemented non-linear Parkinson volatility dampening.** — Parametrized volatility gating with a power function effectively suppresses signals during high-variance regimes, improving recency-weighted metrics and consistency.
3. **Refined the microstructure signal synthesis by reducing reversion weights.** — Lowering the weight of the fast mean-reversion component decreases churn and turnover costs, directly improving the signal_turnover_ann and net_pnl.

