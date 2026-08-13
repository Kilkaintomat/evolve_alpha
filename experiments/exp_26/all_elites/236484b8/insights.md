# Factor `236484b8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9f98c5bd`; explore=`79743b89`; inspirations=`716cb3e1`, `3c7456ef`

## Why this mutation
The refined strategy combines institutional trend momentum with a non-linear microstructure-driven volume gate to stabilize ranking. By increasing the memory of the trend signal and scaling the overnight gap more aggressively, we expect to lower excessive turnover while capturing independent structural alpha.

## Insights used
- turnover_reduction
- risk_tuning
- new_mechanism

## Concrete changes from the parent
1. **Increased the trend momentum lookback and smoothing parameter using DECAYLINEAR(180) instead of 120.** — Extending the window reduces signal noise and high-churn responses to transient volatility, directly addressing the high turnover regularizer penalty observed in parent metrics.
2. **Replaced the squared Parkinson volatility gate with a square-root power (pow(0.5)) and introduced a volume-price correlation signal.** — Softening the volatility gate reduces premature signal death in moderate regimes, while adding volume-price correlation captures flow-based conviction, increasing the robustness and independence of the signal.

