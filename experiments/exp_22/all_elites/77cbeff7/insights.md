# Factor `77cbeff7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d6dca84c`; explore=`26662550`; inspirations=`8fefb0b8`, `2ab1da82`

## Why this mutation
I am combining the high-performing liquidity-adjusted momentum from Parent 1 with the microstructural sensitivity of Parent 2. By replacing the simple return-based momentum with a turnover-normalized, macro-interaction-aware signal and applying a decay-linear smoothing, I aim to preserve the high RankIC while drastically reducing the turnover regularizer penalty.

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies on simple momentum, which suffers from high style correlation (0.887). Introduce a macro-conditioned tilt, such as interacting momentum with Brent or USDRUB returns to capture regime-specific alpha.
- [strategy_mutation][beneficial][medium]: The Amihud-based liquidity adjustment is a strong component. Try replacing the linear ratio with a cross-sectional ZSCORE to normalize the impact of outlier illiquid stocks on the momentum signal.
- [strategy_mutation][fragile][high]: The negative martin_recency (-2.257) suggests poor tail-risk management. Incorporate a volatility-scaling mechanism (e.g., dividing by TS_STD of returns) to dampen signals during high-volatility periods.

## Concrete changes from the parent
1. **Implemented macro-regime interaction by scaling the momentum signal with the recent trend of USDRUB returns using correlation-based sensitivity.** — This allows the momentum signal to adapt its bias based on currency risk regimes, helping to lower style correlation with pure momentum strategies.
2. **Replaced linear liquidity adjustment with cross-sectional ZSCORE-normalization to better handle illiquidity outliers.** — Z-scoring ensures that the signal remains robust across different market environments where liquidity levels vary wildly, a key requirement for stable cross-sectional ranking.
3. **Added volatility scaling by dividing the momentum signal by a trailing 20-day standard deviation.** — This directly targets the negative martin_recency by preventing high-volatility, low-information periods from driving portfolio turnover and drawdowns.

