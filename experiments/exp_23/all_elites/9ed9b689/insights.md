# Factor `9ed9b689` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ef9dbd23`; explore=`35f2aa02`; inspirations=`159efd09`, `f86a91c1`

## Why this mutation
The current factor suffers from extreme turnover (266) and poor recency performance due to overly static volatility scaling and long-term momentum. By replacing the static volatility filter with a more responsive, cross-sectionally normalized Parkinson proxy and shortening the trend-capture windows, we aim to improve information decay while reducing signal churn.

## Insights used
- turnover_reduction
- momentum_decay
- volatility_scaling

## Concrete changes from the parent
1. **Transitioned from long-term static EMA denominator to a cross-sectionally normalized, shorter-window Parkinson-range volatility filter.** — Static long-term filters fail to adapt to regime shifts; using a shorter, cross-sectionally relative volatility scaling allows the signal to dampen itself during high-noise market regimes more effectively.
2. **Shortened the trend-capture momentum window from 252 days to 60 days.** — Long-term momentum is too slow for the current microstructure-heavy signal; a shorter window improves the information decay horizon and responsiveness to recent idiosyncratic performance.
3. **Implemented a rank-based liquidity weighting instead of a binary Amihud penalty.** — Continuous weighting ensures the factor remains active in liquid regimes while automatically suppressing noise in illiquid names, rather than forcing binary exclusion which destabilizes signal cross-sections.

