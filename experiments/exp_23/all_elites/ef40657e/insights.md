# Factor `ef40657e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d934d2dc`; explore=`fd1379de`; inspirations=`f5cc5e9f`, `0b4d1f2d`

## Why this mutation
I am introducing a regime-aware volatility-of-volatility (vol-of-vol) measure and a 5-day beta-neutralization adjustment to address the low RankIC and high turnover issues. This combines the robust macro-scaling seen in successful parents with new microstructure-sensitive features to improve alpha capture while moderating churn.

## Insights used
- feature_engineering[beneficial][medium]
- strategy_mutation[beneficial][low]
- turnover_reduction[harmful][high]

## Concrete changes from the parent
1. **Added a 'volatility-of-volatility' (vol-of-vol) feature using rolling standard deviation of daily Parkinson ranges.** — This feature acts as a penalty for lottery-like, hyper-volatile stocks which often underperform in long-only books. It improves the risk-adjusted return by filtering out unstable price regimes.
2. **Integrated a 5-day short-lag residual beta adjustment to the momentum component.** — This captures intraday shifts in market reaction that 60-day or 252-day beta measures miss, improving the RankIC by aligning the signal closer to current market-residual behavior.
3. **Increased EMA/DECAYLINEAR windows for core momentum signals.** — This directly targets the high signal turnover (157.3) noted in lineage, stabilizing the rankings and reducing transaction costs incurred by excessive churning.

