# Factor `03ef849f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2f1c28af`; explore=`33fdf5c3`; inspirations=`fbf06af4`, `8c965426`

## Why this mutation
I am introducing a robust liquidity-risk filter using the Amihud ratio and replacing the volatile macro-scaling with a sigmoidal regime filter to improve signal consistency. These changes address the high turnover and poor drawdown management while leveraging proven microstructure mechanisms.

## Insights used
- turnover_optimization: The factor_autocorr_raw (0.833) is below the ideal 0.9. Increase the DECAYLINEAR windows (currently 200/60) to further dampen noise and reduce the signal_turnover_ann penalty.
- mechanism_discovery: Introduce a liquidity-risk factor using Amihud's ratio (abs(ret) / value) to punish illiquid names more explicitly, addressing the low selection_pnl relative to the raw fitness_core.
- strategy_mutation: The macro-conditioned regime filter (regime_mask) creates unstable signals due to linear scaling. Replace with a binary or sigmoidal threshold to improve consistency and reduce noise in low-volatility regimes.

## Concrete changes from the parent
1. **Implemented a liquidity-risk filter using the Amihud ratio, defined as the ratio of absolute returns to dollar turnover, to penalize illiquid, noisy stocks.** — Illiquid names often exhibit higher noise and lower predictability; explicitly penalizing them helps separate signal from microstructure noise, improving the quality of the long-only book.
2. **Replaced linear macro-trend scaling with a sigmoidal regime mask using a trailing EMA-based volatility-normalized trend.** — Linear scaling is hypersensitive to outliers. A sigmoidal approach (using a smooth tanh-like mapping) ensures the regime filter transitions gradually, reducing noise in the final signal.
3. **Extended DECAYLINEAR windows from 200/60 to 252/120 to increase signal persistence.** — Longer decay windows dampen day-to-day noise, forcing the factor to capture structural trends rather than transient shocks, which is critical for reducing annual turnover.

