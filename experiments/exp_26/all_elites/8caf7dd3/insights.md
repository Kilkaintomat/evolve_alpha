# Factor `8caf7dd3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8dbbbebb`; explore=`07a3beba`; inspirations=`5b023ca6`, `fdca5b97`

## Why this mutation
I have combined the liquidity-based volume anomalies from the lineage with a robust, beta-neutralized momentum signal. By using non-linear transformations (SIGNEDPOWER) on abnormal volume and extending the smoothing window, I target lower turnover and higher consistency, directly addressing the identified fitness gaps.

## Insights used
- [mechanism_diversification]
- [turnover_optimization]
- [performance_gap]

## Concrete changes from the parent
1. **Integrated an abnormal volume signal using a 60-day turnover ratio with a non-linear SIGNEDPOWER transformation.** — High-conviction liquidity spikes often precede price reversals or trend accelerations; non-linear scaling helps capture these events more aggressively while filtering noise.
2. **Implemented explicit beta-neutralization by residualizing momentum against the market return.** — The performance gap between fitness and b2_net_pnl indicates that the ranking relies too heavily on market beta; removing this improves the quality of alpha signals.
3. **Extended EMA smoothing window to 120 days and combined with cross-sectional ZSCORE normalization.** — This targets a reduction in signal turnover to minimize costs while maintaining a stable, low-churn ranking that aligns with the desired rank_autocorr targets.

