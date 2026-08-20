# Factor `3229994b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`60ec458c`; explore=`1749b4cc`; inspirations=`def4d358`, `fcaca789`

## Why this mutation
To optimize the reversal mechanism, I introduced a microstructure-informed signal based on the ratio of overnight gaps to intraday range, replacing noisy short-term price-volume correlations. By applying a 60-bar decay-linear smoother, I effectively reduced signal turnover and captured the intended intermediate-term reversal anomaly, guided by the insights regarding signal stability and microstructure-based mean reversion.

## Insights used
- turnover_optimization
- microstructure_logic
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a microstructure-informed reversal signal using the ratio of overnight gaps to intraday range.** — Overnight gaps encapsulate information diffusion, while intraday range gauges liquidity. By normalizing the gap against the range, we identify price moves that exceed liquidity capacity, which historically revert. This improves robustness vs. simple price-volume correlations.
2. **Increased signal smoothing from EMA(21) to DECAYLINEAR(60).** — Excessive turnover in short-window signals was eroding the Martin ratio. A longer, decay-weighted window emphasizes recent information while suppressing daily noise, aligning turnover with the <10x target.

