# Factor `7ddba2c7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2d91b5c2`; explore=`56c9da5d`; inspirations=`5246652a`, `1a86bfb5`

## Why this mutation
The current mechanism relies on an overly reactive 10-day EMA that increases turnover costs significantly. I am introducing a macro-conditional regime filter based on USDRUB trends and replacing the binary volume-shock with a continuous ZSCORE normalization to improve signal robustness and reduce style crowding.

## Insights used
- turnover_optimization
- style_diversification
- signal_processing

## Concrete changes from the parent
1. **Replaced the binary volume-shock threshold with a continuous ZSCORE of relative volume.** — Binary thresholds create edge effects that lead to noisy signals; continuous normalization ensures that the signal strength scales smoothly with volume anomalies, improving robustness.
2. **Integrated a 60-day USDRUB macro-trend filter to modulate signal exposure.** — Using currency trends as a regime-aware filter helps adapt the strategy to broader macro conditions, which lowers style_max_corr by introducing exogenous dependencies.
3. **Increased EMA window from 10 to 20 days and shifted from simple ZSCORE to DECAYLINEAR for structural smoothing.** — Reducing signal churn is critical for the beta-neutral book; this change targets the high signal_turnover_ann (59.9) to optimize the turnover regularizer penalty.

