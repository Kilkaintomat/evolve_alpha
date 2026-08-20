# Factor `39b8ab94` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`88afc093`; explore=`63cc1482`; inspirations=`cf3b6caa`, `f0a0d89a`

## Why this mutation
The current macro-correlation mechanism is stagnant and noisy, yielding near-zero RankIC. I have replaced this with a price-volume discrepancy metric (VWAP-close divergence) coupled with an EMA-based rank stabilizer to reduce turnover and align with microstructure frictions, addressing the identified failures in information horizon and signal noise.

## Insights used
- [mechanism_mutation][harmful][high]
- [turnover_regularization][fragile][high]
- [parameter_tuning][beneficial][low]

## Concrete changes from the parent
1. **Replaced macro-correlation with VWAP-close divergence, a structural measure of intraday price pressure; specifically calculated as (close/vwap - 1).** — Correlation to macro factors was too slow and provided little predictive power on the intraday scale. VWAP divergence captures localized price pressure, which is more directly linked to the T+1 execution lag.
2. **Added EMA smoothing to the final factor to stabilize cross-sectional ranks.** — High turnover (296.8) was largely driven by jittery daily signals; EMA smoothing effectively dampens noise and reduces turnover, which is critical for positive fitness after regularizer subtraction.
3. **Switched from adj_close pct_change to raw ret for all return-based computations.** — Aligning the factor's return definition with the market-residual forward return calculation reduces estimation bias and improves the interpretability of the signal.

