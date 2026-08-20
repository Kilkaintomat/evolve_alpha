# Factor `b55c617d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9739acdd`; explore=`a9937ecd`; inspirations=`387ab1af`, `cb295ab5`

## Why this mutation
I am synthesizing the stable structural framework of price-volume interplay with a cross-sectional liquidity filter to address the high-turnover/high-overlap issues of the parents. By combining a volatility-normalized momentum signal with a liquidity-based weight, I aim to improve the signal-to-noise ratio and reduce reliance on fragile daily price flips.

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies on raw price series c. Incorporate liquidity-sensitive metrics like Amihud or turnover ratios to better filter for price impact, as style_max_corr is high (0.829).
- [strategy_mutation][fragile][medium]: The Martin ratio is negative (-2.813), indicating poor drawdown consistency. Integrate a volatility-normalization component, such as dividing by TS_STD, to penalize high-drawdown episodes.
- [noise_reduction][fragile][medium]: The ternary _ite function using pct_change is extremely sensitive to daily noise. Use SMA_CN on the volatility component to stabilize the regime switching input.

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted momentum signal by scaling price-based returns with the inverse of the turnover ratio.** — This stabilizes the signal by reducing the weight of illiquid, high-impact stocks, directly addressing style overlap and improving the robustness of the ranking.
2. **Incorporated volatility normalization using a rolling standard deviation to scale the momentum component.** — This penalizes high-volatility, lower-quality price moves which contributed to the previous poor Martin ratio performance.

