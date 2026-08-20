# Factor `988e53aa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8b4c3c51`; explore=`744ab6b8`; inspirations=`6b830db3`, `d3df829f`

## Why this mutation
The program suffers from excessive turnover and insufficient signal sensitivity. By replacing the static volatility adjustment with a rank-based Amihud liquidity filter and aligning the signal decay to quarterly cycles, I expect to improve the recency-weighted Martin ratio by reducing turnover-induced decay.

## Insights used
- The factor_autocorr_raw of 0.981 is too high, leading to excessive turnover-driven penalties (31.2 annual). Shorten the EMA span from 120 to 40 to increase sensitivity and lower rank churn.
- The model ignores volatility structure. Incorporate Parkinson or Garman-Klass volatility instead of simple TS_STD to better isolate true price range information from overnight noise.
- The factor lacks liquidity-conditional logic. Adding an Amihud-like liquidity penalty (e.g., TS_MEAN(abs(ret)/value, 20)) would help suppress trading in illiquid names that inflate turnover costs.

## Concrete changes from the parent
1. **Implemented rank-based liquidity filtering using the Amihud ratio.** — Amihud captures price impact per ruble of turnover. Using a rank-based filter makes the signal robust to liquidity outliers, reducing churn in illiquid names which directly improves the turnover regularizer.
2. **Switched from simple TS_STD to Parkinson range-based volatility.** — Parkinson volatility uses high and low prices to capture intra-day dispersion more precisely than close-to-close returns, providing a cleaner volatility adjustment for the signal components.
3. **Adjusted temporal smoothing horizon (EMA span) from 120 to 40.** — A shorter EMA span increases responsiveness to recent price trends, aligning the signal's information horizon with the observed decay while lowering rank-churn, which is a major contributor to the current performance penalty.

