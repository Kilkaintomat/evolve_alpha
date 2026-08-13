# Factor `2bd60ade` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`af52efe2`; explore=`f7fd1e3a`; inspirations=`64a9f372`, `4ab2ded5`

## Why this mutation
I am refining the successful beta-residual momentum mechanism by introducing a decay-linear weighted trend to prioritize recent information while maintaining the low-turnover stability of the 40-day EMA. This hybrid approach specifically addresses the poor drawdown consistency (Martin ratio) by enhancing the signal's responsiveness without re-introducing high-turnover noise.

## Insights used
- Factor uses Parkinson volatility (log high/low) to measure structural noise. This is a robust alternative to standard deviation and differentiates from plain momentum clones.
- The 60-day EMA for trend and 20-day for Parkinson volatility are standard. Introduce a decay-linear weighted mean (DECAYLINEAR) to prioritize recent observations over distant ones.

## Concrete changes from the parent
1. **Replaced standard EMA for trend estimation with a DECAYLINEAR (60-bar) weighted average.** — This allows the factor to capture recent trend inflections more effectively than an equal-weighted or simple EMA, improving signal quality during regime shifts while keeping the turnover low.

