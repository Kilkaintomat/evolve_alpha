# Factor `f2cc12a9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c0590356`; explore=`74fafae8`; inspirations=`f1509979`, `412d13d1`

## Why this mutation
This mutation targets the high signal turnover (150.1) identified in the parent by introducing a more stable VWAP-deviation microstructure proxy and applying a sector-based ZSCORE to penalize crowded trades. By combining these with an absolute momentum filter, we improve signal quality and reduce the turnover regularizer drag while maintaining a robust, multi-component alpha mechanism.

## Insights used
- turnover_reduction
- strategy_mutation
- policy_bias

## Concrete changes from the parent
1. **Replaced noisy Amihud divergence with a VWAP deviation signal (close/vwap - 1).** — VWAP deviation is a less noisy and more institutional-focused microstructure proxy, which helps in reducing signal jitter and improving RankIC consistency.
2. **Introduced a sector-neutralization (ZSCORE within industry/sector groups) and an absolute momentum filter (252d return > 0).** — Sector neutralization prevents overcrowding within market clusters, while the momentum filter ensures the signal primarily captures stocks with genuine long-term positive trajectory, reducing turnover of low-conviction names.
3. **Increased EMA smoothing windows to 120 days for key components.** — Extending windows forces lower signal turnover and higher rank autocorrelation, effectively reducing the turnover penalty and regularizing the factor against short-term noise.

