# Factor `37aa22aa` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`4acd96ac`; explore=`0a9d938d`; inspirations=`3549d991`, `1af7adb1`

## Why this mutation
I am combining the high-level macro-tilt approach from the first parent with a robust, volume-weighted trend mechanism and structural smoothing to address the high-turnover failure identified in the exploration lineage. By replacing the noisy high-frequency microstructure logic with liquidity-adjusted trend persistence, I expect to improve both the signal's decay horizon and the B2 net PnL.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [mechanism_reorientation][beneficial][high]

## Concrete changes from the parent
1. **Implemented liquidity-adjusted volume-weighted momentum with a macro-tilt multiplier.** — This replaces noisy microstructure logic with a more persistent trend indicator (volume-weighted price residual) adapted for the Russian market using USDRUB/Brent trends, which helps capture regime shifts.
2. **Added adaptive EMA smoothing to the final signal.** — Reducing signal turnover via EMA is critical for minimizing the turnover regularizer penalty and improving the overall fitness metric, as observed in the lineage for this mechanism.
3. **Normalized output to cross-sectional Z-score.** — Ensures the factor remains stable and robust across different market regimes by focusing on relative cross-sectional performance rather than raw price-based thresholds.

