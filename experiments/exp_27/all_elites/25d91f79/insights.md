# Factor `25d91f79` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c2d51213`; explore=`a8cfd831`; inspirations=`a85a3af2`, `5bfdf648`

## Why this mutation
The previous factors relied on either simple volume-price directionality or raw volume volatility, both of which failed to capture microstructure signals and suffered from extreme inertia. I have replaced these with a multi-mechanistic approach that integrates VWAP-Close divergence (microstructure efficiency) normalized by relative turnover (to stabilize signal) and dynamically adjusts based on the USDRUB regime (macro-context).

## Insights used
- Replace the indicator function (v * sign(ret)) with a range-based vol metric like Parkinson volatility or relative high-low distance, which captures institutional 'footprints' without relying on raw volume spikes.
- Incorporate 'turnover / median(turnover, 60)' to penalize names with transient volume spikes that often distort simple flow-based factors, improving stability.
- Incorporate exogenous macro variables like USDRUB or brent_ret to capture regime-dependent behavior.

## Concrete changes from the parent
1. **Implemented VWAP-Close divergence as a proxy for intraday microstructure price pressure.** — VWAP vs Close divergence measures whether the closing price was pushed by volume or drifted against it, providing a more robust signal than raw volume spikes.
2. **Added a liquidity-stability filter using relative turnover (current/median).** — Normalizing by the 60-day median turnover filters out transient volume noise, ensuring the factor only reacts to sustained shifts in liquidity.
3. **Introduced USDRUB trend conditioning to adjust signal sign based on macro-regime.** — Conditioning on macro variables like USDRUB allows the signal to flip its sign, adapting to different market regimes which is critical for beta-neutral books.

