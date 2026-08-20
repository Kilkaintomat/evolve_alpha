# Factor `ab0124d8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd1c53fa`; explore=`f7af19a5`; inspirations=`62849368`, `7bc103a4`

## Why this mutation
The signal turnover is currently dominated by high-frequency noise from the raw VWAP-price ratio. I replaced the linear ratio with a volatility-normalized, EMA-smoothed divergence mechanism to reduce churn and stabilize the ranking, while incorporating a liquidity-adjusted volume-price interplay to improve structural signal quality.

## Insights used
- High signal turnover (138.3) significantly penalizes fitness via 0.346 turnover_reg.
- The factor current autocorr is 0.722, well below the 0.9 threshold.
- The factor uses Industry Neutralization (INDNEUTRALIZE), which is good, but the underlying signal relies on noisy price delta.

## Concrete changes from the parent
1. **Replaced linear price-VWAP ratio with an EMA-smoothed, volatility-normalized divergence signal.** — Linear price ratios often produce extreme outliers and noisy signals. Smoothing the divergence and scaling by trailing volatility forces the signal to focus on persistent trends rather than intraday anomalies, which improves Autocorr and lowers Turnover.
2. **Integrated an abnormal volume-price correlation component.** — Volume-price interaction captures structural liquidity shocks. By conditioning price drift on volume correlation, the factor prioritizes moves supported by higher trading conviction, strengthening the RankIC.

