# Factor `913a75a7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8b4c3c51`; explore=`f5c39d31`; inspirations=`e7482ed0`, `d433bc88`

## Why this mutation
The current factor suffers from excessive turnover and noise amplification due to SIGNEDPOWER(2) and a 40-day window. I am introducing a more stable liquidity-adjusted mechanism using a Corwin-Schultz spread proxy and EMA-smoothed volatility to reduce churn and improve signal quality.

## Insights used
- turnover_optimization
- mechanism_refinement
- new_mechanism

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread estimation to replace simple price-volume momentum.** — Corwin-Schultz spread provides a robust, microstructure-based liquidity estimate that is less noisy than simple price-volume correlation, helping to isolate genuine alpha liquidity anomalies.
2. **Replaced static median volatility with EMA-smoothed Parkinson volatility.** — EMA smoothing provides dynamic responsiveness to volatility regime shifts, ensuring the model weightings adapt to market shocks faster than a static median window.
3. **Extended signal smoothing window to 90 days and removed SIGNEDPOWER.** — Increasing the smoothing window directly addresses the excessive turnover (47.2) observed in the lineage, while removing the non-linear tail amplification reduces noise-induced rank churn.

