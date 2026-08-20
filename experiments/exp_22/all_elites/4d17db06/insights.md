# Factor `4d17db06` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7925c5fd`; explore=`5c6554cc`; inspirations=`fcec3017`, `6e8c30be`

## Why this mutation
Acting on the beneficial insights to reduce excessive signal lag, I am replacing the slow 126-day momentum with a 21-day trend component and introducing an intraday reversal feature. This hybrid strategy preserves the proven structure of volatility-dampening while incorporating more responsive components to address the poor recency-weighted metrics.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.987) and signal_turnover_ann (31.3) indicate excessive smoothing. The factor is too rigid. Mutate DECAYLINEAR window from 20 to a smaller value (e.g., 5-10) to improve signal responsiveness.
- [policy_bias_optimization][beneficial][high]: The trend_quality component relies on a long 126-day window, contributing to low signal refresh. Introduce a short-term (5-21 day) component to capture faster regime shifts and improve recent performance (martin_recency -4.12).
- [policy_bias_optimization][beneficial][medium]: The component 'gap' is just RANK((o/prev_c)-1). Evaluate the interaction of overnight gaps vs intraday returns (intra_ret = close/open). Separating these adds information beyond the simple overnight gap index.

## Concrete changes from the parent
1. **Shortened the primary momentum window from 126 days to 21 days and reduced the DECAYLINEAR smoothing window from 20 to 8.** — High autocorrelation and turnover metrics suggest the factor was overly rigid; shortening these windows increases responsiveness to recent market regime shifts.
2. **Added an intraday reversal component defined as the negative RANK of the daily return (close/open - 1).** — MOEX liquid stocks exhibit strong mean reversion patterns; adding this feature exploits short-term microstructure frictions that simple momentum ignores.

