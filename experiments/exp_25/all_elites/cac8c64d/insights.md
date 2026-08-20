# Factor `cac8c64d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`baf48999`; explore=`5625b1f8`; inspirations=`8253c0c7`, `fcb9c4cf`

## Why this mutation
I addressed the high turnover and weak predictive power of the parent momentum mechanisms by implementing a 20-day liquidity-adjusted price-volume interaction. By incorporating Parkinson range volatility and volume-price correlation over a 20-day window, the mechanism targets microstructure-driven inefficiencies rather than simple momentum, while enforcing signal stability through longer lookbacks.

## Insights used
- Current mechanism is a simple RSI-like price reversal signature. Fitness (-1.758) is hindered by high turnover (114.4) and low IC (0.0077). Shift towards volume-price interplay or liquidity-based anomalies.
- The 6-bar window is too short, causing high turnover (114.4) and negative fitness due to turnover regularizer. Increase lookback window to 20-60 bars to reduce churn and improve signal stability.
- The factor relies on a simple linear combination of close and open prices. Introduce non-linearities or interactions between intraday gaps and overnight returns to differentiate from standard momentum.

## Concrete changes from the parent
1. **Replaced short-window return momentum with a 20-day price-volume correlation feature.** — Short-term momentum factors suffer from high churn and rapid decay. Moving to a 20-day window aligns the factor with standard market cycles and reduces transaction costs.
2. **Incorporated Parkinson range volatility as a risk-adjustment scaling factor.** — Liquidity and volatility interactions are robust predictors of future returns. Scaling the factor by the range (High-Low) helps filter out noisy price movements common in illiquid names.

