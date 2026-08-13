# Factor `cad0125d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`970cf473`; explore=`9058fe78`; inspirations=`732c2d24`, `b06aa2c3`

## Why this mutation
I am combining the structural robustness of ZSCORE-normalized residual alpha with a faster, responsive volatility dampener and a more granular overnight gap anomaly. This approach aims to restore the alpha strength seen in higher-performing lineages while maintaining the low-turnover benefits of the parent's EMA smoothing.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented a 10-day Parkinson vol lookback for dynamic dampening.** — Replacing the 60-day window with a 10-day lookback allows the factor to capture sudden regime shifts and shocks more effectively, protecting the book from transient volatility spikes.
2. **Replaced sign-normalized gap with ZSCORE of log-gap return.** — Using ZSCORE instead of sign() preserves the magnitude of overnight price gaps, allowing the model to distinguish between mild noise and extreme overnight anomalies, thereby improving idiosyncratic alpha detection.
3. **Reduced EMA smoothing from 150 to 80 days.** — The 150-day window was overly sluggish; 80 days provides a better balance between signal persistence (low turnover) and responsiveness to recent price trends.

