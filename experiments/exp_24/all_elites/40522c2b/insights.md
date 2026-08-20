# Factor `40522c2b` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`45e6fcff`; explore=`ab0124d8`; inspirations=`2b694a72`, `3c3e19e4`

## Why this mutation
The current model suffers from excessive signal turnover and volatility-related drag. By extending the decay window and introducing Parkinson volatility for risk-normalization, we align with the 252-day recency fitness metric while improving drawdown robustness.

## Insights used
- turnover_regularization
- mechanism_rebalancing
- threshold_tuning

## Concrete changes from the parent
1. **Increased signal smoothing window from 40 to 90 days using DECAYLINEAR to improve persistence.** — Longer decay windows reduce daily rank churn, directly addressing the turnover regularizer penalty which was identified as a primary drag on fitness.
2. **Replaced return-based volatility normalization (std) with Parkinson range-based volatility (high/low).** — Parkinson volatility captures intraday range risk more effectively than return std, providing a more stable denominator for risk-adjusting microstructure signals.
3. **Introduced ZSCORE normalization for the abnormal volume component.** — Standardizing the volume input prevents extreme liquidity spikes from dominating the signal, ensuring that microstructure anomalies are properly balanced against trading pressure.

