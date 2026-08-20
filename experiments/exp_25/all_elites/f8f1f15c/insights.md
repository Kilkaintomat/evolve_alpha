# Factor `f8f1f15c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e4b30e2a`; explore=`5625b1f8`; inspirations=`8253c0c7`, `ec3b8894`

## Why this mutation
I have combined the robust range-based volatility structure inspired by Parkinson range with a liquidity-conditioned price-flow mechanism to address the noise and turnover issues of both parents. This approach replaces volatile, high-turnover signals with a more persistent, microstructure-informed rank based on the interplay between volume-weighted price trends and liquidity shocks.

## Insights used
- [mechanism_design][harmful][high]: The current factor uses a volatile squared-transformation of price-volatility. The high autocorrelation (0.95) and poor fitness suggest the mechanism captures noise rather than alpha. Replace with liquidity-conditioned volume-price interplay.
- [mechanism_design][fragile][medium]: The use of TS_STD(ret, 20) in a conditional statement is statistically noisy. Replace with more robust range-based volatility metrics like Parkinson range (high/low) to improve signal-to-noise ratio in rank IC.
- [strategy_mutation][beneficial][medium]: The factor shows a style_max_corr of 0.45, suggesting it is not fully overlapping with canonical styles. Focus on exploiting this niche by adding liquidity-beta components (e.g., Amihud liquidity shocks) to differentiate further.

## Concrete changes from the parent
1. **Replaced squared price-volatility with a range-based volatility metric (Parkinson range) and integrated it with volume-weighted price pressure.** — Parkinson range provides a more stable, robust estimate of daily volatility by utilizing high and low prices rather than just close-to-close returns, which reduces the noise identified in the original mechanism. This should improve the signal-to-noise ratio in the cross-sectional ranking.
2. **Incorporated liquidity-conditioned volume-price interaction by scaling the price trend by the inverse of the relative turnover.** — By conditioning the price trend on turnover, we filter for signals where price movement is supported by liquidity, which helps distinguish genuine alpha from ephemeral noise and reduces excessive signal turnover.

