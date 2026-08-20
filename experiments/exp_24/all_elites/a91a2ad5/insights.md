# Factor `a91a2ad5` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`64e7c772`; explore=`e40cbfe2`; inspirations=`4a9668af`, `86cd254a`

## Why this mutation
I am combining the microstructure-based pressure signal from the parent with a new liquidity-conditioning mechanism to improve risk-adjusted returns and lower style correlation. By incorporating a volatility-range normalization and smoothing, I expect to reduce signal turnover and stabilize the rank-based alpha.

## Insights used
- The current factor uses price-volume interaction (high-low range). With a signal_turnover_ann of 84.4, the strategy is too active. Increase the SMA_CN window or apply decay to slow down signal turnover.
- The factor lacks liquidity conditioning. Incorporate a turnover-to-ADV ratio or Amihud liquidity measure as a multiplier to the signal to bias ranks toward more tradable assets.
- The factor relies on raw high/low. Switch to relative price levels (e.g., (close - low) / (high - low)) to capture intraday mean reversion more effectively than the raw range.

## Concrete changes from the parent
1. **Introduced liquidity-weighting by multiplying the raw signal by a smoothed turnover ratio.** — This biases the ranking toward more liquid stocks with stable trading activity, which helps reduce impact costs and improves execution in the long-only book.
2. **Replaced raw range-based signal with a relative price position (close status in range) normalized by Parkinson volatility.** — Using relative price levels within the daily range captures mean-reversion signals more effectively than raw differences, while Parkinson volatility normalization improves drawdown management compared to standard deviation.
3. **Increased signal smoothing window and applied a stronger decay function.** — This addresses the high turnover reported in historical metrics by slowing the frequency of rank updates, lowering the turnover regularizer hit.

