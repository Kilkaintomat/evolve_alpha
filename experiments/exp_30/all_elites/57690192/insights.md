# Factor `57690192` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9f51479c`; explore=`a7f41ecb`; inspirations=`66b503d3`, `3957a3e1`

## Why this mutation
I am combining the microstructure-based reversal mechanism with a much more robust smoothing and volatility-scaling architecture to mitigate the high turnover and signal instability observed in recent runs. By replacing the brittle liquidity filter with a rank-based measure and significantly increasing the decay window, I expect to stabilize the signal and improve the fitness core.

## Insights used
- [turnover_optimization]
- [volatility_scaling]
- [beta_residual_alignment]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 20 to 120 bars to penalize high-frequency churn and prioritize persistent alpha.** — High signal turnover was a major driver of poor fitness in recent iterations; a longer decay window enforces a more stable ranking that incurs fewer transaction costs.
2. **Replaced the brittle liquidity filter (abs(ret)/val) with a rank-normalized liquidity metric and introduced a capped Parkinson volatility measure.** — Existing liquidity and volatility scalers were highly sensitive to outliers on low-liquidity bars, causing the signal to spike; normalizing these inputs ensures a more robust cross-sectional distribution.
3. **Explicitly incorporated REGBETA-based residualization on the returns before computing the reversal signal.** — Recent lineage shows poor beta-neutral performance; residualizing early ensures the reversal signal captures idiosyncratic mean-reversion rather than market-driven noise.

