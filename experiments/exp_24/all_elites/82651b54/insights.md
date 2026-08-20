# Factor `82651b54` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b08b95a3`; explore=`0195e4f0`; inspirations=`d662eb15`, `f7fa82e9`

## Why this mutation
I am addressing the high turnover and autocorrelation issues identified in the parent programs by increasing smoothing and tightening volatility constraints. I introduce a distance-to-high penalty to address drawdown sensitivity and refine the liquidity adjustment using a turnover interaction, keeping the mechanism grounded in proven microstructure principles.

## Insights used
- [strategy_mutation][harmful][high]: The current signal turnover (46.8) is high relative to the autocorr (0.908), hurting fitness via the 0.0025 multiplier. Increase the EMA smoothing window from 63 to 126 to reduce churn.
- [mechanism_expansion][beneficial][high]: The amihud_score (res_ret/volume) is a strong liquidity bias. Introduce an interaction with 'turnover' (volume/shares_out) to better differentiate between retail-driven volatility and institutional liquidity constraints.
- [strategy_mutation][beneficial][high]: The negative martin_recency indicates the strategy suffers from drawdowns. Incorporate a 'distance to rolling 252-day high' penalty term to avoid catching falling knives during prolonged corrections.

## Concrete changes from the parent
1. **Increased EMA smoothing window from 63 to 126 bars to reduce signal churn and transaction costs.** — High signal turnover penalized the fitness metric directly; extending the smoothing window lowers the frequency of trades for the long-only book, preserving capital.
2. **Incorporated a 'distance to rolling 252-day high' penalty term to detect and avoid 'falling knives'.** — This structural penalty suppresses names in deep drawdowns, which are prone to further underperformance and tail risk, directly addressing the negative Martin recency.
3. **Refined the liquidity-adjusted return by interacting the Amihud score with daily turnover ratio.** — By multiplying the price impact metric by turnover, the factor better discriminates between institutional liquidity and retail-driven volatility, prioritizing names where price moves are more likely to be sustainable.

