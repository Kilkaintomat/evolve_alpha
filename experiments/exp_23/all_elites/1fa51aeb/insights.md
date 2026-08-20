# Factor `1fa51aeb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cdfeadf9`; explore=`b4064f4c`; inspirations=`9ac28948`, `1fe96117`

## Why this mutation
The factor currently suffers from high turnover and style crowding due to over-reactive momentum components and noisy microstructure proxies. I am introducing a more robust vol-price divergence mechanism and refining the momentum decay structure to better align with the 14-day observed decay horizon, while softening the regime gates to reduce signal churn.

## Insights used
- strategy_mutation: High factor_autocorr_raw (0.975) and signal_turnover_ann (35.0) indicate excessive inertia preventing agile response. Mutation should introduce a faster decay or a non-linear sensitivity to short-term liquidity shocks.
- parameter_tuning: The momentum signal relies on a 60-day DECAYLINEAR, but the recency-weighted ICIR (2.501) is strong. Increase the weighting on shorter-term components (e.g., 20-day) to improve recency-weighted fitness.
- style_diversification: Style_max_corr (0.864) is high, indicating significant overlap with existing momentum/reversal clones. Incorporate a fresh mechanism like 'volume-price correlation' or 'intraday gap persistence' to lower style correlation.

## Concrete changes from the parent
1. **Transition to a dual-horizon momentum decay structure (20/40 days) combined with a robust vol-price divergence penalty.** — Replacing the monolithic 60-day momentum with a 20/40-day blend improves recency-weighted fitness, while the divergence penalty reduces reliance on noisy price action and lowers style correlation.
2. **Refined Parkinson volatility regime gate using a sigmoid transform with a decreased 30-day window.** — Increasing the responsiveness of the volatility gate by shortening the lookback and softening the transition prevents sudden, turnover-inducing signal drops in volatile periods.

