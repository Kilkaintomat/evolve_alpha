# Factor `b3b984eb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`37ddcecd`; explore=`3826fa10`; inspirations=`c9c913b3`, `cd1ab316`

## Why this mutation
The signal stability is improved by increasing the DECAYLINEAR window from 5 to 60 to reduce churn and turnover costs. We add liquidity conditioning using Amihud-style ZSCORE normalization to differentiate stocks better, and introduce a 252-day trend anchor to reduce noise in the recency-weighted metrics.

## Insights used
- [turnover_optimization]
- [new_mechanism]
- [performance_bottleneck]

## Concrete changes from the parent
1. **Increased signal smoothing window from 5 to 60 bars.** — High turnover (81.7) and high autocorrelation were dragging down the net fitness score. Increasing the DECAYLINEAR window directly addresses the turnover penalty through improved signal persistence.
2. **Applied ZSCORE normalization to Amihud liquidity proxy.** — Replacing RANK with ZSCORE for the Amihud illiquidity measure allows the factor to better differentiate extreme illiquid stocks, improving overall cross-sectional robustness.
3. **Added long-term (252-day) trend anchor.** — Introducing a long-term return component stabilizes the factor against transient noise and helps mitigate the negative martin_recency observed in recent performance blocks.

