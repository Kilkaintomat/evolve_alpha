# Factor `f1509979` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`95876600`; explore=`aa7e29a9`; inspirations=`fdf7e24c`, `53509d84`

## Why this mutation
The current factor shows high signal responsiveness but suffers from excessive turnover and drawdown inconsistency. By shortening the EMA windows slightly to improve responsiveness while normalizing the volatility regime, we aim to stabilize the rank-correlation and improve the recency-weighted Martin ratio.

## Insights used
- High factor_autocorr_raw (0.971) and high signal_turnover_ann (45.4) indicate the factor is too slow, causing unnecessary turnover penalties. Reduce EMA smoothing windows (e.g., from 8 to 3-5) to increase responsiveness.
- The lottery_penalty (TS_MAX) has a small negative weight (-0.05). Given lottery-seeking behavior often precedes reversals or underperformance, increase this weight to better filter out high-volatility, low-quality stocks.
- Replace standard EMA in the final smoothing with DECAYLINEAR to give more weight to recent information, which should help improve recency-weighted metrics like martin_recency.

## Concrete changes from the parent
1. **Adjusted signal smoothing from EMA(8) to DECAYLINEAR(5) to prioritize recent rank information.** — Moving from a uniform EMA to a linear decay gives more weight to the most recent daily information, which is critical for reducing turnover penalty while maintaining high RankICIR.
2. **Increased the lottery_penalty weight from 0.05 to 0.15.** — Increasing the penalty on high-volatility lottery stocks helps remove low-quality names from the long-only book, improving the quality of the top-ranked decile.

