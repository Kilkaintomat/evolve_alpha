# Factor `3ffe28b3` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`49bf367d`; explore=`8890559a`; inspirations=`d32b8de0`, `f90fb3e0`

## Why this mutation
The factor suffers from high turnover and style crowding, heavily relying on momentum-based path persistence. I redirected the alpha mechanism from momentum to microstructure-based intraday reversal and liquidity risk premia to improve signal independence and reduce turnover.

## Insights used
- strategy_mutation[harmful][high]: Factor is overly dependent on momentum (style_max_corr=0.887). Shift mechanism from price-path persistence to microstructure-based signals like Corwin-Schultz spread or signed volume-price divergence.
- turnover_optimization[harmful][high]: High turnover (55.3) penalizes fitness. Current factor is too sensitive to daily noise; increase decay on trend components to stabilize rankings and reduce turnover costs.

## Concrete changes from the parent
1. **Replaced the R-squared momentum trend core with a Corwin-Schultz-based microstructure spread signal.** — Moving from momentum to microstructure-based reversal targets a different anomaly (microstructure friction vs trend), helping to lower style_max_corr and improve signal diversity.
2. **Introduced a 252-day decay-weighted liquidity persistence filter to replace the 20-day Amihud proxy.** — Longer decay periods stabilize the liquidity adjustment, reducing the daily churn (autocorrelation) and lowering the turnover penalty, which was a major source of fitness degradation.

