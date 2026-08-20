# Factor `5a6a1033` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a0d9fd2c`; explore=`d7afff91`; inspirations=`cf1fd631`, `7803a162`

## Why this mutation
Acting on high turnover and poor consistency insights, I introduce a volatility-normalized, macro-conditioned trend-reversal signal. By integrating USDRUB-trend modulation and replacing simple volatility with Parkinson range-based scaling, the mechanism improves stability and dampens noise.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias][beneficial][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced simple standard deviation normalization with Parkinson range-based volatility scaling.** — Parkinson range vol captures intraday extremes, providing a more robust risk-adjustment than daily price standard deviation, which reduces noise and improves signal distribution stability.
2. **Added a USDRUB 252d macro-trend regime filter.** — Conditioning the trend signal on the long-term Ruble macro-regime helps dampen signal exposure during adverse macro environments, improving RankIC and consistency.
3. **Incorporated a 21-bar reversal component to replace the 5-bar one.** — Slower reversal windows significantly reduce signal turnover (churn) compared to short-term 5-bar windows, helping lower turnover costs while maintaining responsiveness.

