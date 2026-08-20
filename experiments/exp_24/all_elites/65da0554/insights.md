# Factor `65da0554` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ec6ba8e`; explore=`ca907563`; inspirations=`628f8741`, `8a90f8b8`

## Why this mutation
The signal turnover was excessively high (30.1) due to reactive weighting and short-term volatility denominators. I replaced the linear volatility adjustment with a non-linear power-based approach and extended the recursive smoothing windows to optimize for execution efficiency and signal persistence.

## Insights used
- High signal turnover (30.1) relative to autocorrelation (0.889) indicates excessive daily rebalancing. Increase DECAYLINEAR windows beyond 240/480 to penalize short-term noise and reduce execution cost.
- The final volatility normalization (std_adj_long/short) is currently linear. Introduce a non-linear power transform (e.g., SIGNEDPOWER) to stronger suppress high-volatility, low-quality names.
- Martin_recency (-2.825) is poor despite positive net_pnl, indicating high drawdown risk. Introduce a drawdown or volatility penalty directly into the final_signal ranking logic to mitigate tail risk.

## Concrete changes from the parent
1. **Extended decay smoothing windows from 240/480 to 480/960 and introduced a SIGNEDPOWER transform on the volatility normalization denominator.** — Increasing the decay horizon forces the alpha to ignore high-frequency noise, directly addressing the excessive churn (30.1 turnover). Applying SIGNEDPOWER to the volatility denominator provides a non-linear penalty to high-volatility names, effectively suppressing lottery-like, high-drawdown stocks.
2. **Replaced the linear regime mask with a broader moving-average-based tanh filter.** — Broadening the regime filter reduces sensitivity to local market shocks, preventing the signal from flipping prematurely during minor volatility spikes, which stabilizes the cross-sectional ranking.

