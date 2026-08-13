# Factor `8fc471b1` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`900f0de6`; explore=`47908c30`; inspirations=`eaff599d`, `42b30ffc`

## Why this mutation
The previous signal suffered from extreme turnover and unstable residualization. This mutation introduces a cross-sectional lead-lag mechanism by calculating the rolling correlation between stock returns and market returns (lead-lag effect), and replaces the volatile overnight gap with a robust 5-day mean-reversion signal, while smoothing everything via a more stable EMA window.

## Insights used
- Introduce a cross-sectional lead-lag mechanism using TS_CORR between individual stock returns and market return (mkt_ret) over 60 days to better capture alpha not explained by beta.
- Amihud liquidity (ret.abs() / value) is highly volatile. Use TS_MEAN(amihud, 20) to smooth the liquidity penalty, reducing the turnover (currently 82.0) without losing its signal quality.
- The overnight gap signal (o/c.shift(1)-1) generates high churn. Replace it with a 5-day mean-reversion component to better align with the 3-day holding period implicit in the T+2 fitness.

## Concrete changes from the parent
1. **Implemented a lead-lag signal using 60-day rolling correlation between stock returns and market returns.** — Correlations between individual stocks and the market often exhibit persistence; using this as a signal captures alpha relative to market beta that isn't captured by simple linear residualization.
2. **Replaced the high-turnover overnight gap signal with a 5-day mean-reversion component and smoothed the Amihud liquidity penalty using a 20-day mean.** — These changes reduce the signal's high-frequency noise and lower the annual turnover regularizer, which was the primary driver of poor fitness.

