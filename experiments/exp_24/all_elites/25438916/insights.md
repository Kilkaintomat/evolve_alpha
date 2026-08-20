# Factor `25438916` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9058fe78`; explore=`5bcf9b99`; inspirations=`e64dbcc5`, `e9551e30`

## Why this mutation
The signal currently suffers from high turnover and weak idiosyncratic alpha. I am introducing a liquidity-adjusted Amihud metric to replace the weak beta-residual component and implementing a faster 20-day Parkinson-normalized gap signal to better capture microstructure anomalies while retaining the robust trend consistency logic.

## Insights used
- turnover_optimization
- alpha_refining
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced beta-residual returns with an Amihud liquidity-risk feature (ZSCORE(abs(ret)/value)).** — Beta-neutrality has proven weak in this lineage; switching to an Amihud measure exploits liquidity anomalies which are generally more persistent and less noisy than beta-residual estimation errors.
2. **Introduced a volatility-scaled overnight gap signal using a 20-day Parkinson filter.** — Overnight gaps provide a high-frequency signal that captures microstructure dynamics missing from the current 60-day trend focus, helping to diversify the signal source.
3. **Increased the primary smoothing window to a 150-day DECAYLINEAR filter.** — Expanding the smoothing window reduces the churn observed in the 34.7 annual turnover metric, aligning the signal's information horizon with the long-only book requirements.

