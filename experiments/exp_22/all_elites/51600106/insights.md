# Factor `51600106` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a8c7b0de`; explore=`216a4d6e`; inspirations=`c1e1f625`, `ccd713a0`

## Why this mutation
This factor combines a liquidity-based anomaly (Corwin-Schultz proxy) with an overnight gap component to capture microstructure frictions, replacing the noisy raw return-summation of the parent. By normalizing the signal with ZSCORE and applying DECAYLINEAR, we improve consistency and reduce the turnover regularizer penalty.

## Insights used
- The factor relies on raw return sums. The high turnover (122.6) and low ic_decay_horizon (2.9) suggest this is purely short-term noise. Replace return sums with liquidity-adjusted volume-price interaction dynamics.
- Introduce an overnight gap component (Open/Close shift) to exploit the distinct information flow between overnight and intraday regimes.
- Directly normalize the factor using ZSCORE(x) per bar.

## Concrete changes from the parent
1. **Integrated an overnight gap return component (Open/Close) and a microstructure proxy (High/Low spread) normalized by daily volatility.** — Overnight gaps often reflect distinct information processing compared to intraday moves. Normalizing by volatility (TS_STD) prevents transient spikes from dominating the ranking, improving the Martin ratio.
2. **Replaced simple return sum windows with DECAYLINEAR smoothing.** — DECAYLINEAR gives higher weight to recent information while preserving a longer memory, which reduces signal noise and churn compared to a simple fixed-window sum.

