# Factor `3660dbbd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ef9dbd23`; explore=`35f2aa02`; inspirations=`159efd09`, `3c4c1aa5`

## Why this mutation
This evolution transitions from the high-turnover mechanism of the exploration parent toward a more robust, decay-balanced structure inspired by the high-fitness parent's microstructure interplay. By integrating a shorter-term residual momentum signal with a volatility-normalized microstructure friction term, we optimize for both persistence and responsiveness to regime shifts.

## Insights used
- turnover_reduction
- momentum_decay
- volatility_scaling

## Concrete changes from the parent
1. **Replaced the ultra-long 252-day momentum decay with a responsive 30-day residual momentum term.** — This increases signal responsiveness to recent idiosyncratic performance, directly addressing the low IC decay observed in the previous generation's high-turnover experiments.
2. **Introduced a liquidity-weighted Amihud penalty using a 60-day median.** — Continuous liquidity weighting is more stable than binary exclusions, reducing churn while suppressing signals during liquidity-drained periods.
3. **Shifted volatility scaling to a 30-day window instead of a static 252-day EMA.** — A shorter window allows the signal to dynamically adapt to regime-based market volatility spikes, preventing noisy signals from dominating the cross-section during high-volatility environments.

