# Factor `080aecb9` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1b347e06`; explore=`1b57c0c3`; inspirations=`4a4408bd`, `fbc06123`

## Why this mutation
The current factor suffers from high turnover and style saturation; I am implementing a liquidity-adjusted microstructure signal to replace the rigid price-range ratio and improve signal stability. By integrating Amihud-style illiquidity scaling and reducing the EMA smoothing window to 15, I target a more responsive and robust alpha that discourages high-churn, low-conviction trades.

## Insights used
- [mechanism_expansion][beneficial][high]: Current signal ignores liquidity risk. Integrate an Amihud illiquidity proxy (1/|ret| / value) as a cross-sectional filter to bias against stocks with high price-impact costs.
- [parameter_tuning][rigid][medium]: EMA(40) is too slow for the alpha decay (22.1). Reduce the EMA window to 10-15 to better capture the information horizon of the underlying microstructure components.
- [strategy_mutation][harmful][high]: The factor relies on a price-range ratio (GTJA #52) which is style-correlated (style_max_corr 0.954).

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity multiplier to penalize stocks with high price-impact relative to their volume; specifically, calculated `1.0 / (abs(ret) * value + 1e-9)`.** — High price impact signals often represent noise or execution risk in a long-only book. Scaling the signal by an illiquidity proxy biases the ranking toward higher-quality liquidity, reducing market-impact slippage and improving the fitness of the selection series.
2. **Reduced the EMA smoothing window from 40 to 15 bars.** — The information decay horizon (22.1 bars) is significantly shorter than the previous 40-bar smoothing, which induced lag and excess churn. A 15-bar window aligns better with the empirical information half-life.

