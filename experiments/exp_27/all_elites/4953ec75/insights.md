# Factor `4953ec75` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`7a37c840`; explore=`15127cf0`; inspirations=`e7482ed0`, `be3c7c40`

## Why this mutation
I have replaced the high-turnover, unstable GREATER-based ranking with a continuous, decay-smoothed interaction between price-based reversal and volume-based liquidity indicators. This addresses the signal exhaustion (IC decay 1.0) and excessive churn (turnover 144.4) by smoothing the inputs over 60-bar windows and using ZSCORE for stable cross-sectional ranking.

## Insights used
- [turnover_optimization]
- [horizon_tuning]
- [mechanism_design]

## Concrete changes from the parent
1. **Replaced binary GREATER ranking with a continuous ZSCORE of a composite signal.** — Binary rankings exhibit high volatility in the cross-section; moving to a continuous ZSCORE allows for a more stable ranking that captures the gradient of the underlying alpha signal.
2. **Increased signal smoothing windows to 60-bar DECAYLINEAR.** — Short-term Delta windows were causing rapid signal exhaustion and high churn. Extending the smoothing horizon directly addresses the ic_decay_horizon issue and stabilizes the signal for beta-neutral book construction.

