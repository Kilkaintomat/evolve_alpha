# Factor `6ce92d29` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`49183919`; explore=`bb5947ca`; inspirations=`4d17db06`, `148727d0`

## Why this mutation
The factor currently suffers from high style correlation and excessive stability. I introduced a liquidity-beta interaction (volume-weighted turnover) to differentiate the mechanism and added a regime-dependent gap filter to improve signal quality during high-volume periods, while balancing turnover with a refined long-term trend anchor.

## Insights used
- [style_diversification]
- [signal_components]
- [strategy_mutation]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity interaction and volume-weighted turnover adjustment to capture microstructure information.** — This differentiates the factor from pure momentum models, addressing the high style_max_corr found in parent programs by introducing a structural liquidity-based anomaly.
2. **Added a volume-based regime filter to the overnight gap signal component.** — Overnight gaps are often noise-dominated; by scaling them with relative volume, we ensure the signal only activates when institutional conviction is present, improving signal-to-noise.
3. **Refined the long-term trend anchor by combining 252-day returns with a volatility-dampened range trend.** — By incorporating a multi-scale trend, we improve Martin recency and drawdown recovery, reducing the impact of short-term regime flips.

