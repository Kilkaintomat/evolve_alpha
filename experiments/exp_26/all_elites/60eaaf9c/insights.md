# Factor `60eaaf9c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ac45ba5`; explore=`edb3723a`; inspirations=`08b9a653`, `0675fa0f`

## Why this mutation
I am synthesizing the high-performing components from the first parent (vol/mom/illiquidity) with the microstructure insights from the second parent (gap/spread). By replacing the noisy 5-day EMA with a 60-day DECAYLINEAR smoothing and introducing rank-based normalization, I expect to drastically reduce turnover costs while maintaining the signal's information decay decay profile.

## Insights used
- The signal turnover (18.8) is high relative to the slow-churn target (<10x). Use stronger smoothing or longer decay windows on the composite signal to reduce turnover costs.
- The current overnight-gap strategy has high turnover (151) and low t-stat (2.5), suggesting noise sensitivity. The mutation agent should introduce a regime-switching filter based on RUONIA or market volatility.
- Amihud illiquidity is currently a 60-day median. Shorten the window to 20-30 days to capture faster transitions in microstructure friction, improving recency-weighted RankICIR.

## Concrete changes from the parent
1. **Replaced short-window EMA filters with 60-day DECAYLINEAR smoothing for all factor components; specifically applied to the integrated composite signal.** — Short-window EMAs (5-day) were causing excessive signal noise and trading churn. DECAYLINEAR(60) provides a longer information memory, effectively reducing signal turnover and costs while preserving rank consistency.
2. **Shifted Amihud illiquidity calculation from a 60-day to a 25-day median window and integrated a RUONIA-based volatility filter.** — Capturing microstructure frictions (Amihud) requires responsiveness to recent liquidity transitions. Shortening the window improves recency-weighted RankICIR, while the RUONIA filter adds regime-awareness to reduce noise in high-volatility environments.
3. **Standardized all signal components using the RANK transform instead of ZSCORE before linear combination.** — ZSCORE is sensitive to cross-sectional outliers that can dominate the signal when combined. RANK-based normalization ensures that each alpha component has a uniform cross-sectional impact, preventing outlier bias in the beta-neutral book construction.

